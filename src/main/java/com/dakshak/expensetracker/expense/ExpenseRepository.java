package com.dakshak.expensetracker.expense;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;

public interface ExpenseRepository extends JpaRepository<Expense, Long> {

    Optional<Expense> findByIdAndUserId(Long id, Long userId);

    @Query("""
            SELECT e FROM Expense e
            WHERE e.userId = :userId
              AND (:from IS NULL OR e.date >= :from)
              AND (:to IS NULL OR e.date <= :to)
              AND (:categoryId IS NULL OR e.categoryId = :categoryId)
            ORDER BY e.date DESC, e.id DESC
            """)
    List<Expense> search(@Param("userId") Long userId,
                         @Param("from") LocalDate from,
                         @Param("to") LocalDate to,
                         @Param("categoryId") Long categoryId);

    @Query("""
            SELECT COALESCE(e.categoryId, 0) AS categoryId, COALESCE(SUM(e.amount), 0) AS total
            FROM Expense e
            WHERE e.userId = :userId AND e.date BETWEEN :from AND :to
            GROUP BY e.categoryId
            """)
    List<CategoryTotal> sumByCategoryBetween(@Param("userId") Long userId,
                                             @Param("from") LocalDate from,
                                             @Param("to") LocalDate to);

    interface CategoryTotal {
        Long getCategoryId();
        java.math.BigDecimal getTotal();
    }
}
