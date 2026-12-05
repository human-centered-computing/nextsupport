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
        var jwt=token(institution,"nextsupport.view","nextunknown.view");
        var e=assertThrows(ResponseStatusException.class,() ->
            api.answer(jwt,"nextunknown",new SupportApi.Question("question")));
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
    @Test void allCatalogModulesRemainScopedAndMissingGuidesNeverCallModel() {
        var catalog = new SupportCatalog();
        assertEquals(49, catalog.modules().size());
        var calls = new AtomicInteger();
        var service = new SupportApi(institution, (token, question, docs) -> {
            calls.incrementAndGet();
            assertFalse(docs.isEmpty());
            return "Grounded draft";
        });
        for (var module : catalog.modules()) {
            var jwt = token(institution, "nextsupport.view", module.permission());
            assertTrue(service.modules(jwt).getBody().stream().anyMatch(m -> m.id().equals(module.id())));
            service.guides(jwt,module.id());
            int before = calls.get();
            var answer = service.answer(jwt,module.id(),new SupportApi.Question("How do I use "+module.name()+"?"));
            if (module.guides().isEmpty()) {
                assertTrue(answer.getBody().sources().isEmpty());
                assertEquals(before,calls.get());
                assertTrue(answer.getBody().answer().contains("Kaynak yetersiz"));
            } else assertEquals(before+1,calls.get());
            if (!module.id().equals("nextsupport"))
                assertThrows(ResponseStatusException.class, () -> service.guides(token(institution,"nextsupport.view"),module.id()));
        }
    }

    @Test void agentContractKeepsConfidentialSourcesAndGuideAccessOnOutage() throws Exception {
        var status = new AtomicInteger(200);
        var calls = new AtomicInteger();
        var server = com.sun.net.httpserver.HttpServer.create(new java.net.InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/api/nextai/agents/support-ai/generate", exchange -> {
            calls.incrementAndGet();
            var body = new String(exchange.getRequestBody().readAllBytes(),java.nio.charset.StandardCharsets.UTF_8);
            assertTrue(body.contains("CONFIDENTIAL"));
            assertTrue(body.contains("bdfc2c495ef11d62a833d79d09013308949bd9bb"));
            assertFalse(body.contains("nextid/blob"));
            byte[] response = "{\"text\":\"Synthetic agent answer\"}".getBytes(java.nio.charset.StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type","application/json");
            exchange.sendResponseHeaders(status.get(),response.length);
            exchange.getResponseBody().write(response);exchange.close();
        });
        server.start();
        try {
            var service = new SupportApi(institution,"http://127.0.0.1:"+server.getAddress().getPort());
            var jwt = token(institution,"nextsupport.view","nextnotify.view");
            assertEquals("Synthetic agent answer",service.answer(jwt,"nextnotify",new SupportApi.Question("What is NextNotify?")).getBody().answer());
            status.set(503);
            assertEquals(HttpStatus.SERVICE_UNAVAILABLE,assertThrows(ResponseStatusException.class,()->service.answer(jwt,"nextnotify",new SupportApi.Question("What is NextNotify?"))).getStatusCode());
            assertEquals(2,service.guides(jwt,"nextnotify").getBody().size());
            assertEquals(2,calls.get());
        } finally {server.stop(0);}
    }

}
