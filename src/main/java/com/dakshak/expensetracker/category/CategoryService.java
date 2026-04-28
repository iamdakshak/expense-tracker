package com.dakshak.expensetracker.category;

import com.dakshak.expensetracker.category.dto.CategoryDto;
import com.dakshak.expensetracker.category.dto.CategoryRequest;
import com.dakshak.expensetracker.common.BadRequestException;
import com.dakshak.expensetracker.common.NotFoundException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
public class CategoryService {

    private final CategoryRepository categoryRepository;

    public List<CategoryDto> list(Long userId) {
        return categoryRepository.findAllByUserIdOrderByNameAsc(userId).stream()
                .map(CategoryService::toDto)
                .toList();
    }

    @Transactional
    public CategoryDto create(Long userId, CategoryRequest req) {
        if (categoryRepository.existsByUserIdAndNameIgnoreCase(userId, req.name())) {
            throw new BadRequestException("Category with that name already exists");
        }
        Category c = Category.builder()
                .userId(userId)
                .name(req.name().trim())
                .color(normalizeColor(req.color()))
                .build();
        return toDto(categoryRepository.save(c));
    }

    @Transactional
    public CategoryDto update(Long userId, Long id, CategoryRequest req) {
        Category c = categoryRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new NotFoundException("Category not found"));
        c.setName(req.name().trim());
        c.setColor(normalizeColor(req.color()));
        return toDto(c);
    }

    @Transactional
    public void delete(Long userId, Long id) {
        Category c = categoryRepository.findByIdAndUserId(id, userId)
                .orElseThrow(() -> new NotFoundException("Category not found"));
        categoryRepository.delete(c);
    }

    private static String normalizeColor(String color) {
        if (color == null || color.isBlank()) return null;
        return color.startsWith("#") ? color : "#" + color;
    }

    static CategoryDto toDto(Category c) {
        return new CategoryDto(c.getId(), c.getName(), c.getColor());
    }
}
