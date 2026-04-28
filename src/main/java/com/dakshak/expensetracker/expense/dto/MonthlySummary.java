package com.dakshak.expensetracker.expense.dto;

import java.math.BigDecimal;
import java.util.List;

public record MonthlySummary(String month, BigDecimal total, List<CategoryBreakdown> byCategory) {

    public record CategoryBreakdown(Long categoryId, String categoryName, String color, BigDecimal total) {}
}
