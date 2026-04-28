package com.dakshak.expensetracker.auth;

import org.springframework.security.core.context.SecurityContextHolder;

public final class CurrentUser {

    private CurrentUser() {}

    public static Long requireId() {
        Object principal = SecurityContextHolder.getContext().getAuthentication().getPrincipal();
        if (principal instanceof UserPrincipal up) return up.id();
        throw new IllegalStateException("No authenticated user in context");
    }
}
