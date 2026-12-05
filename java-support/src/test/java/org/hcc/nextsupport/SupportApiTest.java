package org.hcc.nextsupport;

import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.server.ResponseStatusException;
import static org.junit.jupiter.api.Assertions.*;

class SupportApiTest {
    private final UUID institution = UUID.randomUUID();
    private final AtomicInteger modelCalls = new AtomicInteger();
    private final SupportApi api = new SupportApi(institution, (token, question, docs) -> {
        modelCalls.incrementAndGet();
        assertTrue(docs.stream().allMatch(d -> d.url().contains("/nextnotify/")));
        return "Synthetic model answer";
    });
    private Jwt token(UUID tenant, String... roles) {
        return Jwt.withTokenValue("synthetic").header("alg","none").subject("fixture")
            .claim("institution_id", tenant.toString()).claim("realm_access",Map.of("roles",List.of(roles))).build();
    }
    @Test void authorizedUserReceivesPinnedGuidesAndAnswer() {
        var jwt = token(institution,"nextsupport.view","nextnotify.view");
        var guides = api.guides(jwt,"nextnotify");
        assertEquals("no-store",guides.getHeaders().getCacheControl());
        assertFalse(guides.getBody().isEmpty());
        var reply = api.answer(jwt,"nextnotify",new SupportApi.Question("What is NextNotify?"));
        assertEquals("Synthetic model answer",reply.getBody().answer());
        assertEquals(guides.getBody(),reply.getBody().sources());
        assertEquals(1,modelCalls.get());
    }
    @Test void wrongTenantOrModuleRoleDoesNotCallModel() {
        for (var jwt : List.of(token(UUID.randomUUID(),"nextsupport.view","nextnotify.view"),
                               token(institution,"nextsupport.view"),
                               token(institution,"nextnotify.view"))) {
            var e = assertThrows(ResponseStatusException.class,() ->
                api.answer(jwt,"nextnotify",new SupportApi.Question("question")));
            assertEquals(HttpStatus.FORBIDDEN,e.getStatusCode());
        }
        assertEquals(0,modelCalls.get());
    }
    @Test void unsupportedModuleDoesNotCallModel() {
        var jwt=token(institution,"nextsupport.view","nextvote.view");
        var e=assertThrows(ResponseStatusException.class,() ->
            api.answer(jwt,"nextvote",new SupportApi.Question("question")));
        assertEquals(HttpStatus.NOT_FOUND,e.getStatusCode());
        assertEquals(0,modelCalls.get());
    }
    @Test void unconfiguredAiLeavesIndependentGuideAccess() {
        var service=new SupportApi(institution,"");
        var jwt=token(institution,"nextsupport.view","nextnotify.view");
        assertEquals(HttpStatus.SERVICE_UNAVAILABLE,assertThrows(ResponseStatusException.class,() ->
            service.answer(jwt,"nextnotify",new SupportApi.Question("question"))).getStatusCode());
        assertEquals(HttpStatus.OK,service.guides(jwt,"nextnotify").getStatusCode());
    }
}
