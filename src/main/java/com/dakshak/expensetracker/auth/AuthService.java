package com.dakshak.expensetracker.auth;

import com.dakshak.expensetracker.auth.dto.AuthRequests.AuthResponse;
import com.dakshak.expensetracker.auth.dto.AuthRequests.LoginRequest;
import com.dakshak.expensetracker.auth.dto.AuthRequests.RegisterRequest;
import com.dakshak.expensetracker.common.BadRequestException;
import com.dakshak.expensetracker.user.User;
import com.dakshak.expensetracker.user.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final AuthenticationManager authenticationManager;
    private final JwtService jwtService;

    @Transactional
    public AuthResponse register(RegisterRequest req) {
        if (userRepository.existsByUsername(req.username())) {
            throw new BadRequestException("Username already taken");
        }
        if (userRepository.existsByEmail(req.email())) {
            throw new BadRequestException("Email already registered");
        }
        User user = User.builder()
                .username(req.username())
                .email(req.email())
                .passwordHash(passwordEncoder.encode(req.password()))
                .build();
        userRepository.save(user);
        String token = jwtService.issue(user.getId(), user.getUsername());
        return new AuthResponse(token, user.getId(), user.getUsername());
    }

    public AuthResponse login(LoginRequest req) {
        Authentication auth = authenticationManager.authenticate(
                new UsernamePasswordAuthenticationToken(req.username(), req.password()));
        UserPrincipal principal = (UserPrincipal) auth.getPrincipal();
        String token = jwtService.issue(principal.id(), principal.username());
        return new AuthResponse(token, principal.id(), principal.username());
    }
}
