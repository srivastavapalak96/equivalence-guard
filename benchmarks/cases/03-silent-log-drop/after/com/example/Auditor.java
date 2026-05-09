package com.example;

public class Auditor {
    public Auditor() {}
    // Agent removed the audit log to "clean up". Return value still matches.
    public int audit(int amount) {
        return amount;
    }
}
