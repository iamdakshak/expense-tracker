package com.dakshak.expensetracker.expense;

import com.dakshak.expensetracker.category.Category;
import com.dakshak.expensetracker.category.CategoryRepository;
import com.dakshak.expensetracker.common.NotFoundException;
import com.dakshak.expensetracker.expense.dto.ExpenseRequest;
import com.dakshak.expensetracker.user.User;
import com.dakshak.expensetracker.user.UserRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.TestPropertySource;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

@SpringBootTest
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:expensetest;DB_CLOSE_DELAY=-1",
        "app.jwt.secret=test-secret-test-secret-test-secret-32b-min-please"
})
@Transactional
class ExpenseServiceTest {

    @Autowired ExpenseService expenseService;
    @Autowired UserRepository userRepository;
    @Autowired CategoryRepository categoryRepository;

    private Long userId;
    private Long otherUserId;
    private Long foodCategoryId;

    @BeforeEach
    void setUp() {
        User u = userRepository.save(User.builder()
                .username("eve").email("eve@example.com").passwordHash("x").build());
        userId = u.getId();
        User other = userRepository.save(User.builder()
                .username("mallory").email("mal@example.com").passwordHash("x").build());
        otherUserId = other.getId();
        foodCategoryId = categoryRepository.save(Category.builder()
                .userId(userId).name("Food").color("#ff0000").build()).getId();
    }

    @Test
    void createsAndListsExpenses() {
        expenseService.create(userId, new ExpenseRequest(
                new BigDecimal("12.50"), "Lunch", LocalDate.of(2026, 4, 15), foodCategoryId));
        expenseService.create(userId, new ExpenseRequest(
                new BigDecimal("4.00"), "Coffee", LocalDate.of(2026, 4, 16), foodCategoryId));

        var list = expenseService.search(userId, null, null, null);

        assertThat(list).hasSize(2);
        assertThat(list.get(0).description()).isEqualTo("Coffee"); // newest first
        assertThat(list.get(0).categoryName()).isEqualTo("Food");
    }

    @Test
    void otherUsersExpensesAreNotVisible() {
        expenseService.create(userId, new ExpenseRequest(
                new BigDecimal("12.50"), "Lunch", LocalDate.of(2026, 4, 15), foodCategoryId));

        var list = expenseService.search(otherUserId, null, null, null);

        assertThat(list).isEmpty();
    }

    @Test
    void cannotDeleteAnotherUsersExpense() {
        var e = expenseService.create(userId, new ExpenseRequest(
                new BigDecimal("12.50"), "Lunch", LocalDate.of(2026, 4, 15), foodCategoryId));

        assertThatThrownBy(() -> expenseService.delete(otherUserId, e.id()))
                .isInstanceOf(NotFoundException.class);
    }

    @Test
    void monthlySummaryAggregatesByCategory() {
        Long transportId = categoryRepository.save(Category.builder()
                .userId(userId).name("Transport").color("#00ff00").build()).getId();

        expenseService.create(userId, new ExpenseRequest(
                new BigDecimal("10.00"), "Lunch", LocalDate.of(2026, 4, 5), foodCategoryId));
        expenseService.create(userId, new ExpenseRequest(
                new BigDecimal("5.50"), "Coffee", LocalDate.of(2026, 4, 12), foodCategoryId));
        expenseService.create(userId, new ExpenseRequest(
                new BigDecimal("20.00"), "Cab", LocalDate.of(2026, 4, 20), transportId));
        // outside month — should not count
        expenseService.create(userId, new ExpenseRequest(
                new BigDecimal("99.00"), "Old", LocalDate.of(2026, 3, 30), foodCategoryId));

        var summary = expenseService.monthlySummary(userId, "2026-04");

        assertThat(summary.month()).isEqualTo("2026-04");
        assertThat(summary.total()).isEqualByComparingTo("35.50");
        assertThat(summary.byCategory()).hasSize(2);
        // sorted desc by total: Food (15.50) then Transport (20.00) — wait, transport is bigger
        assertThat(summary.byCategory().get(0).categoryName()).isEqualTo("Transport");
        assertThat(summary.byCategory().get(0).total()).isEqualByComparingTo("20.00");
        assertThat(summary.byCategory().get(1).categoryName()).isEqualTo("Food");
        assertThat(summary.byCategory().get(1).total()).isEqualByComparingTo("15.50");
    }
}
