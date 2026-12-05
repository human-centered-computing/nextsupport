package org.hcc.nextsupport;

import java.security.KeyPairGenerator;
import java.security.interfaces.RSAPublicKey;
import java.security.interfaces.RSAPrivateKey;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import com.nimbusds.jose.jwk.*;
import com.nimbusds.jose.jwk.source.ImmutableJWKSet;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.*;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.*;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.oauth2.core.*;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties={"support.institution=11111111-1111-4111-8111-111111111111",
    "spring.security.oauth2.resourceserver.jwt.issuer-uri=https://identity.example.invalid/test",
    "spring.security.oauth2.resourceserver.jwt.jwk-set-uri=https://identity.example.invalid/certs"})
@AutoConfigureMockMvc
@Import(SupportRetirementTest.Tokens.class)
class SupportRetirementTest {
    static final String TENANT="11111111-1111-4111-8111-111111111111",ISSUER="https://identity.example.invalid/test";
    static final RSAKey KEY=key();
    static RSAKey key() {
        try {var g=KeyPairGenerator.getInstance("RSA");g.initialize(2048);var k=g.generateKeyPair();
            return new RSAKey.Builder((RSAPublicKey)k.getPublic()).privateKey((RSAPrivateKey)k.getPrivate()).keyID("synthetic").build();
        } catch(Exception e){throw new IllegalStateException(e);}
    }
    @TestConfiguration static class Tokens {
        @Bean JwtDecoder jwtDecoder() throws Exception {
            var decoder=NimbusJwtDecoder.withPublicKey(KEY.toRSAPublicKey()).build();
            decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(JwtValidators.createDefaultWithIssuer(ISSUER),
                jwt->jwt.getAudience().contains("nextsupport-api")?OAuth2TokenValidatorResult.success():OAuth2TokenValidatorResult.failure(new OAuth2Error("invalid_token"))));
            return decoder;
        }
    }
    @Autowired MockMvc mvc;
    String token(String tenant,String...roles) {
        var encoder=new NimbusJwtEncoder(new ImmutableJWKSet<>(new JWKSet(KEY)));
        var claims=JwtClaimsSet.builder().issuer(ISSUER).subject("synthetic").audience(List.of("nextsupport-api"))
            .issuedAt(Instant.now()).expiresAt(Instant.now().plusSeconds(300)).claim("institution_id",tenant)
            .claim("realm_access",Map.of("roles",List.of(roles))).build();
        return encoder.encode(JwtEncoderParameters.from(JwsHeader.with(SignatureAlgorithm.RS256).build(),claims)).getTokenValue();
    }
    @Test void healthIsJavaAndDashboardRequiresIdentity() throws Exception {
        mvc.perform(get("/api/nextsupport/health")).andExpect(status().isOk()).andExpect(jsonPath("$.runtime").value("Java"));
        mvc.perform(get("/api/nextsupport/dashboard")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/nextsupport/dashboard").header("Authorization","Bearer "+token(TENANT,"nextsupport.view","nextnotify.view")))
            .andExpect(status().isOk()).andExpect(jsonPath("$.mode").value("ONLINE_AI")).andExpect(jsonPath("$.moduleCount").value(2))
            .andExpect(jsonPath("$.openTickets").doesNotExist());
    }
    @Test void retiredTicketPathsNeverReadOrCreateRecords() throws Exception {
        var bearer="Bearer "+token(TENANT,"nextsupport.view");
        for(var path:List.of("/tickets","/tickets/old-id","/tickets/old-id/comments","/categories","/services","/openapi.json","/internal/log-events")) {
            mvc.perform(get("/api/nextsupport"+path).header("Authorization",bearer)).andExpect(status().isGone())
                .andExpect(header().string("Cache-Control","no-store")).andExpect(jsonPath("$.error").value("legacy_support_retired"));
        }
        mvc.perform(post("/api/nextsupport/tickets").header("Authorization",bearer).contentType("application/json").content("{\"title\":\"synthetic\"}"))
            .andExpect(status().isGone());
    }
    @Test void retiredPathsKeepInstitutionAndRoleBoundaries() throws Exception {
        mvc.perform(get("/api/nextsupport/tickets")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/nextsupport/tickets").header("Authorization","Bearer "+token("22222222-2222-4222-8222-222222222222","nextsupport.view")))
            .andExpect(status().isForbidden());
        mvc.perform(get("/api/nextsupport/tickets").header("Authorization","Bearer "+token(TENANT,"nextnotify.view")))
            .andExpect(status().isForbidden());
    }
}
