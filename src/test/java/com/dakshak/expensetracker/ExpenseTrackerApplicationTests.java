package com.dakshak.expensetracker;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.TestPropertySource;

@SpringBootTest
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:test;DB_CLOSE_DELAY=-1",
        "app.jwt.secret=test-secret-test-secret-test-secret-32b-min-please"
})
class ExpenseTrackerApplicationTests {

    @Test
    void contextLoads() {
    }
}
