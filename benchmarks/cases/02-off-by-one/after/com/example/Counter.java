package com.example;

public class Counter {
    public Counter() {}
    // The agent "simplified" but the simplification is wrong: increments by 2.
    public int next(int previous) { return previous + 2; }
}
