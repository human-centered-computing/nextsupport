package org.hcc.nextsupport;

import java.util.Map;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/nextsupport")
class SupportStatusApi {
    private final SupportApi support;
    SupportStatusApi(SupportApi support) { this.support = support; }

    @GetMapping("/health")
    ResponseEntity<?> health() {
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(
            Map.of("status","ok","service","nextsupport","runtime","Java","mode","ONLINE_AI"));
    }
    @GetMapping("/dashboard")
    ResponseEntity<?> dashboard(@AuthenticationPrincipal Jwt jwt) {
        var modules = support.modules(jwt).getBody();
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(Map.of(
            "mode","ONLINE_AI","moduleCount",modules.size(),
            "guideModuleCount",modules.stream().filter(SupportApi.ModuleOption::hasGuides).count()));
    }
    @RequestMapping({"/tickets", "/tickets/**", "/categories", "/services", "/openapi.json", "/internal/**"})
    ResponseEntity<?> retired(@AuthenticationPrincipal Jwt jwt) {
        support.modules(jwt); // Institution and support access remain mandatory, including retired links.
        return ResponseEntity.status(HttpStatus.GONE).cacheControl(CacheControl.noStore()).body(Map.of(
            "error","legacy_support_retired","message","The ticket system has been retired. Use online support.",
            "supportUrl","/nextsupport?help=new"));
    }
}
