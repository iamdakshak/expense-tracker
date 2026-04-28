package com.dakshak.expensetracker.expense;

import com.dakshak.expensetracker.category.Category;
import com.dakshak.expensetracker.category.CategoryRepository;
import com.dakshak.expensetracker.common.BadRequestException;
import com.dakshak.expensetracker.common.NotFoundException;
import com.dakshak.expensetracker.expense.dto.ExpenseDto;
import com.dakshak.expensetracker.expense.dto.ExpenseRequest;
import com.dakshak.expensetracker.expense.dto.MonthlySummary;
import com.dakshak.expensetracker.expense.dto.MonthlySummary.CategoryBreakdown;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;
import java.time.format.DateTimeParseException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class ExpenseService {

    private final ExpenseRepository expenseRepository;
    private final CategoryRepository categoryRepository;

    public List<ExpenseDto> search(Long userId, LocalDate from, LocalDate to, Long categoryId) {
        List<Expense> expenses = expenseRepository.search(userId, from, to, categoryId);
        Map<Long, String> categoryNames = loadCategoryNames(userId);
        return expenses.stream()
                .map(e -> toDto(e, categoryNames))
                .toList();
    }

    @Transactional
    public ExpenseDto create(Long userId, ExpenseRequest req) {
        verifyCategory(userId, req.categoryId());
        Expense e = Expense.builder()
                .userId(userId)
                .amount(req.amount())
                .description(req.description())
                .date(req.date())
                .categoryId(req.categoryId())
                .build();
        Expense saved = expenseRepository.save(e);
        return toDto(saved, loadCategoryNames(userId));
    }

    @Transactional
    public ExpenseDto update(Long userId, Long id, ExpenseRequest req) {
        Expense e = expenseRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new NotFoundException("Expense not found"));
        verifyCategory(userId, req.categoryId());
        e.setAmount(req.amount());
        e.setDescription(req.description());
        e.setDate(req.date());
        e.setCategoryId(req.categoryId());
        return toDto(e, loadCategoryNames(userId));
    }

    @Transactional
    public void delete(Long userId, Long id) {
        Expense e = expenseRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new NotFoundException("Expense not found"));
        expenseRepository.delete(e);
    }

    public MonthlySummary monthlySummary(Long userId, String month) {
        YearMonth ym = parseMonth(month);
        LocalDate from = ym.atDay(1);
        LocalDate to = ym.atEndOfMonth();

        List<ExpenseRepository.CategoryTotal> rows = expenseRepository.sumByCategoryBetween(userId, from, to);
        Map<Long, Category> categoriesById = new HashMap<>();
        categoryRepository.findAllByUserIdOrderByNameAsc(userId).forEach(c -> categoriesById.put(c.getId(), c));

        BigDecimal total = BigDecimal.ZERO;
        List<CategoryBreakdown> breakdown = new java.util.ArrayList<>();
        for (var row : rows) {
            BigDecimal rowTotal = row.getTotal() == null ? BigDecimal.ZERO : row.getTotal();
            total = total.add(rowTotal);
            Long catId = row.getCategoryId();
            Category cat = catId == null || catId == 0 ? null : categoriesById.get(catId);
            breakdown.add(new CategoryBreakdown(
                    cat == null ? null : cat.getId(),
                    cat == null ? "Uncategorized" : cat.getName(),
                    cat == null ? null : cat.getColor(),
                    rowTotal
            ));
        }
        breakdown.sort((a, b) -> b.total().compareTo(a.total()));
        return new MonthlySummary(ym.toString(), total, breakdown);
    }

    private void verifyCategory(Long userId, Long categoryId) {
        if (categoryId == null) return;
        categoryRepository.findByIdAndUserId(categoryId, userId)
                .orElseThrow(() -> new BadRequestException("Invalid category for this user"));
    }

    private Map<Long, String> loadCategoryNames(Long userId) {
        Map<Long, String> map = new HashMap<>();
        categoryRepository.findAllByUserIdOrderByNameAsc(userId)
                .forEach(c -> map.put(c.getId(), c.getName()));
        return map;
    }

    private static ExpenseDto toDto(Expense e, Map<Long, String> categoryNames) {
        String catName = e.getCategoryId() == null ? null : categoryNames.get(e.getCategoryId());
        return new ExpenseDto(e.getId(), e.getAmount(), e.getDescription(), e.getDate(),
                e.getCategoryId(), catName);
    }

    private static YearMonth parseMonth(String month) {
        if (month == null || month.isBlank()) return YearMonth.now();
        try {
            return YearMonth.parse(month);
        } catch (DateTimeParseException ex) {
            throw new BadRequestException("month must be YYYY-MM");
        }
    }
}
