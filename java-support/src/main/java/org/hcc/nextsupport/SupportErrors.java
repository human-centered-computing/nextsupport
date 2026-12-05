package org.hcc.nextsupport;

import java.util.Map;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/** Do not let Spring's default validation logger record rejected chat text. */
@RestControllerAdvice
class SupportErrors {
    @ExceptionHandler(MethodArgumentNotValidException.class)
    ResponseEntity<Map<String, String>> invalidQuestion() {
        return ResponseEntity.badRequest().cacheControl(CacheControl.noStore())
            .body(Map.of("error", "invalid_question"));
    }
}
