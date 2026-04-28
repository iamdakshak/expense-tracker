package com.dakshak.expensetracker.category;

import com.dakshak.expensetracker.auth.CurrentUser;
import com.dakshak.expensetracker.category.dto.CategoryDto;
import com.dakshak.expensetracker.category.dto.CategoryRequest;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/categories")
@RequiredArgsConstructor
public class CategoryController {

    private final CategoryService categoryService;

    @GetMapping
    public List<CategoryDto> list() {
        return categoryService.list(CurrentUser.requireId());
    }

    @PostMapping
    public CategoryDto create(@Valid @RequestBody CategoryRequest req) {
        return categoryService.create(CurrentUser.requireId(), req);
    }

    @PutMapping("/{id}")
    public CategoryDto update(@PathVariable Long id, @Valid @RequestBody CategoryRequest req) {
        return categoryService.update(CurrentUser.requireId(), id, req);
    }

    @DeleteMapping("/{id}")
    public void delete(@PathVariable Long id) {
        categoryService.delete(CurrentUser.requireId(), id);
    }
}
