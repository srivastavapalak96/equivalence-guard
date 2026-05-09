package com.example;

public class Auditor {
    public Auditor() {}
    public int audit(int amount) {
        System.err.println("AUDIT: amount=" + amount);
        return amount;
    }
}
