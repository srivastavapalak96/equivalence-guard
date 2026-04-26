package com.eqguard.runner;

import java.io.IOException;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

/**
 * Tiny harness: loads a class from a single jar (via an isolated URLClassLoader),
 * invokes a method by name + descriptor on a default-constructed instance, and
 * prints a one-line JSON outcome to stdout.
 *
 * Stage 1: only no-arg + single-int-arg methods. Stage 2 (next session) adds
 * full descriptor-driven argument parsing for primitives + strings + arrays.
 *
 * Usage:
 *   java -jar runner-harness.jar &lt;jar-path&gt; &lt;class-fqn&gt; &lt;method-name&gt; [arg ...]
 */
public final class Harness {

    private Harness() {}

    public static void main(String[] args) {
        if (args.length < 3) {
            System.err.println(
                "usage: java -jar runner-harness.jar <jar-path> <class-fqn> <method-name> [arg ...]"
            );
            System.exit(2);
            return;
        }

        Path jarPath = Paths.get(args[0]);
        String classFqn = args[1];
        String methodName = args[2];
        String[] methodArgs = new String[args.length - 3];
        System.arraycopy(args, 3, methodArgs, 0, methodArgs.length);

        if (!Files.exists(jarPath)) {
            emitJsonError("jar_not_found", "no such file: " + jarPath);
            System.exit(1);
            return;
        }

        SideEffectRecorder recorder = new SideEffectRecorder();
        try (URLClassLoader loader = new URLClassLoader(
                new URL[] { jarPath.toUri().toURL() },
                ClassLoader.getPlatformClassLoader())) {

            Class<?> klass = Class.forName(classFqn, true, loader);
            Method method = pickMethodByNameAndArity(klass, methodName, methodArgs.length);
            Object instance = klass.getDeclaredConstructor().newInstance();
            Object[] coerced = coerceArgs(method, methodArgs);
            Object returnValue = method.invoke(instance, coerced);
            List<String> sideEffects = recorder.stop();

            emitJsonOk(returnValue, sideEffects);
        } catch (java.lang.reflect.InvocationTargetException reflective) {
            List<String> sideEffects = recorder.stop();
            Throwable cause = reflective.getCause() != null ? reflective.getCause() : reflective;
            emitJsonThrew(cause.getClass().getName(), cause.getMessage(), sideEffects);
        } catch (Exception other) {
            recorder.close();
            emitJsonError("harness_failure", other.getClass().getName() + ": " + other.getMessage());
            System.exit(1);
        }
    }

    private static Method pickMethodByNameAndArity(Class<?> klass, String name, int arity) {
        List<Method> candidates = new ArrayList<>();
        for (Method m : klass.getDeclaredMethods()) {
            if (m.getName().equals(name) && m.getParameterCount() == arity) {
                candidates.add(m);
            }
        }
        if (candidates.size() != 1) {
            throw new IllegalArgumentException(
                "expected exactly one method named '" + name + "' with arity " + arity
                    + ", found " + candidates.size()
            );
        }
        Method picked = candidates.get(0);
        picked.setAccessible(true);
        return picked;
    }

    private static Object[] coerceArgs(Method method, String[] raw) {
        Class<?>[] params = method.getParameterTypes();
        Object[] out = new Object[params.length];
        for (int i = 0; i < params.length; i++) {
            Class<?> p = params[i];
            String r = raw[i];
            if (p == int.class || p == Integer.class) {
                out[i] = Integer.parseInt(r);
            } else if (p == long.class || p == Long.class) {
                out[i] = Long.parseLong(r);
            } else if (p == double.class || p == Double.class) {
                out[i] = Double.parseDouble(r);
            } else if (p == boolean.class || p == Boolean.class) {
                out[i] = Boolean.parseBoolean(r);
            } else if (p == String.class) {
                out[i] = r;
            } else {
                throw new IllegalArgumentException(
                    "unsupported parameter type at index " + i + ": " + p.getName()
                );
            }
        }
        return out;
    }

    // --- JSON emit (no third-party deps to keep the harness fat-jar tiny) ----

    private static void emitJsonOk(Object returnValue, List<String> sideEffects) {
        StringBuilder sb = new StringBuilder();
        sb.append("{");
        sb.append("\"status\":\"ok\",");
        sb.append("\"return_value\":").append(jsonValue(returnValue)).append(",");
        sb.append("\"side_effects\":").append(jsonStringArray(sideEffects));
        sb.append("}");
        System.out.println(sb.toString());
    }

    private static void emitJsonThrew(String fqn, String message, List<String> sideEffects) {
        StringBuilder sb = new StringBuilder();
        sb.append("{");
        sb.append("\"status\":\"threw\",");
        sb.append("\"exception_fqn\":").append(jsonString(fqn)).append(",");
        sb.append("\"exception_message\":").append(jsonString(message)).append(",");
        sb.append("\"side_effects\":").append(jsonStringArray(sideEffects));
        sb.append("}");
        System.out.println(sb.toString());
    }

    private static String jsonStringArray(List<String> values) {
        StringBuilder sb = new StringBuilder();
        sb.append("[");
        for (int i = 0; i < values.size(); i++) {
            if (i > 0) {
                sb.append(",");
            }
            sb.append(jsonString(values.get(i)));
        }
        sb.append("]");
        return sb.toString();
    }

    private static void emitJsonError(String code, String message) {
        StringBuilder sb = new StringBuilder();
        sb.append("{");
        sb.append("\"status\":\"error\",");
        sb.append("\"code\":").append(jsonString(code)).append(",");
        sb.append("\"message\":").append(jsonString(message));
        sb.append("}");
        System.out.println(sb.toString());
    }

    private static String jsonValue(Object value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof Boolean || value instanceof Integer || value instanceof Long
                || value instanceof Double || value instanceof Float || value instanceof Short
                || value instanceof Byte) {
            return value.toString();
        }
        return jsonString(value.toString());
    }

    private static String jsonString(String value) {
        if (value == null) {
            return "null";
        }
        StringBuilder out = new StringBuilder();
        out.append('"');
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            switch (c) {
                case '"' -> out.append("\\\"");
                case '\\' -> out.append("\\\\");
                case '\n' -> out.append("\\n");
                case '\r' -> out.append("\\r");
                case '\t' -> out.append("\\t");
                default -> {
                    if (c < 0x20) {
                        out.append(String.format("\\u%04x", (int) c));
                    } else {
                        out.append(c);
                    }
                }
            }
        }
        out.append('"');
        return out.toString();
    }

    @SuppressWarnings("unused")
    private static String readAllString(Path p) throws IOException {
        return new String(Files.readAllBytes(p));
    }
}
