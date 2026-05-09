package com.example;

public class Validator {
    public Validator() {}
    // Agent swapped the exception type to NPE while "tidying".
    public int requirePositive(int value) {
        if (value <= 0) {
            throw new NullPointerException("must be positive: " + value);
        }
        return value;
    }
}
