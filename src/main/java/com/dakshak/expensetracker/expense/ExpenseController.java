package com.dakshak.expensetracker.expense;

import com.dakshak.expensetracker.auth.CurrentUser;
import com.dakshak.expensetracker.expense.dto.ExpenseDto;
import com.dakshak.expensetracker.expense.dto.ExpenseRequest;
import com.dakshak.expensetracker.expense.dto.MonthlySummary;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDate;
import java.util.List;

@RestController
@RequestMapping("/api/expenses")
@RequiredArgsConstructor
public class ExpenseController {

    private final ExpenseService expenseService;

    @GetMapping
    public List<ExpenseDto> list(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @RequestParam(required = false) Long categoryId
    ) {
        return expenseService.search(CurrentUser.requireId(), from, to, categoryId);
    }

    @PostMapping
    public ExpenseDto create(@Valid @RequestBody ExpenseRequest req) {
        return expenseService.create(CurrentUser.requireId(), req);
    }

    @PutMapping("/{id}")
    public ExpenseDto update(@PathVariable Long id, @Valid @RequestBody ExpenseRequest req) {
        return expenseService.update(CurrentUser.requireId(), id, req);
    }

    @DeleteMapping("/{id}")
    public void delete(@PathVariable Long id) {
        expenseService.delete(CurrentUser.requireId(), id);
    }

    @GetMapping("/summary")
    public MonthlySummary summary(@RequestParam(required = false) String month) {
        return expenseService.monthlySummary(CurrentUser.requireId(), month);
    }
}
