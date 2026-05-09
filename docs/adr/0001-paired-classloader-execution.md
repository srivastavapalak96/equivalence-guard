# ADR 0001: paired-classloader execution in a single JVM

## Status

Accepted (2026-04-21).

## Context

equivalence-guard needs to invoke the same FQN class from two different jars
and observe behaviour for each. Two natural approaches present themselves:

1. **Two JVM subprocesses.** Spawn one `java` per jar, exchange invocation
   plans + outcomes via stdin/stdout JSON, reconcile in Python.
2. **One JVM, two `URLClassLoader` instances.** Load each jar on its own
   classloader within a single harness process; reflectively invoke; capture
   per-call outcomes; serialize to JSON.

## Decision

We use a single JVM with two `URLClassLoader` instances. The harness lives in
`tools/runner-harness/` and is loaded as a fat-jar; the Python side calls
`java -jar runner-harness.jar before.jar com.example.Foo bar 1 2`, parses the
JSON line on stdout, and repeats for the after-jar.

## Consequences

### Positive
- One JVM startup per case-pair instead of two -- meaningful when running
  hundreds of cases against a Maven module on a developer laptop.
- Both `URLClassLoader`s share the platform classloader (so
  `java.lang.String` is the same object in both worlds), but neither sees the
  other -- so two jars carrying the same FQN class do not collide.
- Reflective invocation (`Class.forName(..., loader)`,
  `klass.getDeclaredMethod`) is straightforward in pure JDK code; no Byte
  Buddy or ASM dependency for the basic flow.

### Negative
- Static fields on classes that the harness loads (e.g. on
  `java.lang.System`) are still shared. The `SideEffectRecorder` re-points
  `System.out` / `System.err`, which is correct because both worlds share
  that root, but bookkeeping for any per-world static state needs care.
- Memory does not isolate between worlds: a `before.jar` invocation can
  hand a reference to an object back to the harness, where the after-jar
  invocation could in principle observe the leak. We mitigate by serialising
  outcomes to JSON (primitive types only) before crossing class-world
  boundaries.

## Alternatives considered

- **Subprocess per jar.** Cleaner isolation, but ~10x slower for the small
  hot path of a refactor PR (1-3 changed classes, dozens of methods). The
  pipeline already feels slow at one JVM per case-pair; doubling it would
  push interactive use out of reach.
- **`ScriptEngine` / Nashorn-style sandbox.** Java's removed Nashorn; modern
  alternatives (GraalVM polyglot) are heavyweight and bring a Graal runtime
  that won't match the JVM the user actually runs in production.
- **Bytecode rewriting + module system.** JPMS isolation could work but
  forces every input jar to be re-packaged as a module. We need to accept
  jars as-is.

## When to revisit

- If we ever need to exercise classes that take static-singleton locks at
  load time (e.g. logback, log4j). The current single-JVM model means both
  jars race on the same lock.
- If we extend the harness to capture filesystem side effects via Byte
  Buddy, the static-field leakage concern becomes more pressing.
