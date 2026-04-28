package com.dakshak.expensetracker.config;

import com.dakshak.expensetracker.category.Category;
import com.dakshak.expensetracker.category.CategoryRepository;
import com.dakshak.expensetracker.expense.Expense;
import com.dakshak.expensetracker.expense.ExpenseRepository;
import com.dakshak.expensetracker.user.User;
import com.dakshak.expensetracker.user.UserRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;
import java.util.List;

@Component
@RequiredArgsConstructor
@Slf4j
public class DataSeeder implements CommandLineRunner {

    private final UserRepository userRepository;
    private final CategoryRepository categoryRepository;
    private final ExpenseRepository expenseRepository;
    private final PasswordEncoder passwordEncoder;

    @Override
    @Transactional
    public void run(String... args) {
        if (userRepository.count() > 0) return;

        User demo = userRepository.save(User.builder()
                .username("demo")
                .email("demo@example.com")
                .passwordHash(passwordEncoder.encode("demo1234"))
                .build());

        var categories = categoryRepository.saveAll(List.of(
                Category.builder().userId(demo.getId()).name("Food").color("#ef4444").build(),
                Category.builder().userId(demo.getId()).name("Transport").color("#3b82f6").build(),
                Category.builder().userId(demo.getId()).name("Entertainment").color("#a855f7").build(),
                Category.builder().userId(demo.getId()).name("Bills").color("#f59e0b").build()
        ));

        LocalDate firstOfMonth = YearMonth.now().atDay(1);
        long food = categories.get(0).getId();
        long transport = categories.get(1).getId();
        long fun = categories.get(2).getId();
        long bills = categories.get(3).getId();

        expenseRepository.saveAll(List.of(
                expense(demo.getId(), "12.50", "Lunch — sandwich shop", firstOfMonth.plusDays(1), food),
                expense(demo.getId(), "4.00", "Coffee", firstOfMonth.plusDays(2), food),
                expense(demo.getId(), "32.40", "Groceries", firstOfMonth.plusDays(3), food),
                expense(demo.getId(), "15.00", "Cab to airport", firstOfMonth.plusDays(4), transport),
                expense(demo.getId(), "60.00", "Train pass", firstOfMonth.plusDays(5), transport),
                expense(demo.getId(), "18.99", "Movie ticket", firstOfMonth.plusDays(7), fun),
                expense(demo.getId(), "120.00", "Electricity", firstOfMonth.plusDays(10), bills)
        ));

        log.info("Seeded demo user (username=demo, password=demo1234) with {} categories and 7 expenses",
                categories.size());
    }

    private Expense expense(Long userId, String amount, String description, LocalDate date, Long categoryId) {
        return Expense.builder()
                .userId(userId)
                .amount(new BigDecimal(amount))
                .description(description)
                .date(date)
                .categoryId(categoryId)
                .build();
    }
}
