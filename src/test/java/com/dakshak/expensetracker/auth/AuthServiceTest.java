package com.dakshak.expensetracker.auth;

import com.dakshak.expensetracker.auth.dto.AuthRequests.LoginRequest;
import com.dakshak.expensetracker.auth.dto.AuthRequests.RegisterRequest;
import com.dakshak.expensetracker.common.BadRequestException;
import com.dakshak.expensetracker.user.UserRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.test.context.TestPropertySource;
import org.springframework.transaction.annotation.Transactional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

@SpringBootTest
@TestPropertySource(properties = {
        "spring.datasource.url=jdbc:h2:mem:authtest;DB_CLOSE_DELAY=-1",
        "app.jwt.secret=test-secret-test-secret-test-secret-32b-min-please"
})
@Transactional
class AuthServiceTest {

    @Autowired AuthService authService;
    @Autowired UserRepository userRepository;

    @Test
    void registersAndIssuesToken() {
        var res = authService.register(new RegisterRequest("alice", "alice@example.com", "password123"));

        assertThat(res.token()).isNotBlank();
        assertThat(res.username()).isEqualTo("alice");
        assertThat(userRepository.existsByUsername("alice")).isTrue();
    }

    @Test
    void rejectsDuplicateUsername() {
        authService.register(new RegisterRequest("bob", "bob@example.com", "password123"));

        assertThatThrownBy(() ->
                authService.register(new RegisterRequest("bob", "other@example.com", "password123"))
        ).isInstanceOf(BadRequestException.class);
    }

    @Test
    void loginSucceedsWithCorrectPassword() {
        authService.register(new RegisterRequest("carol", "carol@example.com", "password123"));

        var res = authService.login(new LoginRequest("carol", "password123"));

        assertThat(res.token()).isNotBlank();
        assertThat(res.username()).isEqualTo("carol");
    }

    @Test
    void loginFailsWithWrongPassword() {
        authService.register(new RegisterRequest("dave", "dave@example.com", "password123"));

        assertThatThrownBy(() ->
                authService.login(new LoginRequest("dave", "wrong"))
        ).isInstanceOf(BadCredentialsException.class);
    }
}
