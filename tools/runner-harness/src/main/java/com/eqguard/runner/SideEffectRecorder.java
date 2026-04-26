package com.eqguard.runner;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.util.ArrayList;
import java.util.List;

/**
 * Capture an ordered log of process-level side effects produced during a single
 * method invocation.
 *
 * Stage 1 captures stdout + stderr writes. Future stages can attach a Byte
 * Buddy agent to intercept FileOutputStream / Socket / static field stores
 * without modifying user code, but stdout/stderr alone covers a meaningful
 * fraction of refactor-introduced regressions (drift in log output is the
 * single most common observable difference after an LLM refactor).
 */
final class SideEffectRecorder implements AutoCloseable {

    private final PrintStream originalStdout;
    private final PrintStream originalStderr;
    private final ByteArrayOutputStream stdoutBuffer;
    private final ByteArrayOutputStream stderrBuffer;

    SideEffectRecorder() {
        this.originalStdout = System.out;
        this.originalStderr = System.err;
        this.stdoutBuffer = new ByteArrayOutputStream();
        this.stderrBuffer = new ByteArrayOutputStream();
        System.setOut(new PrintStream(stdoutBuffer, true));
        System.setErr(new PrintStream(stderrBuffer, true));
    }

    /**
     * Stop intercepting and return the recorded events as ordered "stream:line"
     * tokens, one per non-empty line.
     */
    List<String> stop() {
        System.setOut(originalStdout);
        System.setErr(originalStderr);
        List<String> events = new ArrayList<>();
        appendLines(events, "stdout", stdoutBuffer.toString());
        appendLines(events, "stderr", stderrBuffer.toString());
        return events;
    }

    @Override
    public void close() {
        System.setOut(originalStdout);
        System.setErr(originalStderr);
    }

    private static void appendLines(List<String> sink, String stream, String captured) {
        if (captured == null || captured.isEmpty()) {
            return;
        }
        for (String line : captured.split("\\R", -1)) {
            if (!line.isEmpty()) {
                sink.add(stream + ":" + line);
            }
        }
    }
}
