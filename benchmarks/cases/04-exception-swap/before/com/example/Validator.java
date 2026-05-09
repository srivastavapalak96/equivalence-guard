package com.example;

public class Validator {
    public Validator() {}
    public int requirePositive(int value) {
        if (value <= 0) {
            throw new IllegalArgumentException("must be positive: " + value);
        }
        return value;
    }
}
