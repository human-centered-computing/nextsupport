package org.hcc.nextsupport;

import java.util.*;
import tools.jackson.databind.json.JsonMapper;

/** Reviewed, versioned guide excerpts only; never fetch user-selected URLs. */
final class SupportCatalog {
    record Module(String id, String name, String permission, List<SupportApi.Guide> guides) {}
    private final Map<String, Module> modules;
    SupportCatalog() {
        try (var input = SupportCatalog.class.getResourceAsStream("/support-catalog.json")) {
            var entries = JsonMapper.builder().build().readValue(input, Module[].class);
            var indexed = new LinkedHashMap<String, Module>();
            for (var entry : entries) {
                if (!entry.id().matches("next[a-z0-9-]{1,60}") || indexed.containsKey(entry.id()))
                    throw new IllegalArgumentException("Invalid support module");
                for (var guide : entry.guides()) {
                    if (!guide.url().matches("https://github\\.com/human-centered-computing/[a-z0-9-]+/blob/[a-f0-9]{40}/.+")
                        || guide.excerpt().length() > 1600)
                        throw new IllegalArgumentException("Unpinned support guide");
                }
                indexed.put(entry.id(), new Module(entry.id(), entry.name(), entry.permission(), List.copyOf(entry.guides())));
            }
            modules = Collections.unmodifiableMap(indexed);
        } catch (Exception e) { throw new IllegalStateException("Invalid approved support catalogue", e); }
    }
    Collection<Module> modules() { return modules.values(); }
    Module get(String id) { return modules.get(id); }
    List<SupportApi.Guide> evidence(String id, String question) {
        var terms = Arrays.stream(question.toLowerCase(Locale.ROOT).split("[^\\p{L}\\p{N}]+"))
            .filter(t -> t.length() > 2 && !t.equals(id)).distinct().toList();
        return get(id).guides().stream().sorted(Comparator.comparingLong((SupportApi.Guide g) -> {
            var text = (g.title() + " " + g.excerpt()).toLowerCase(Locale.ROOT);
            return terms.stream().filter(text::contains).count();
        }).reversed()).limit(4).toList();
    }
}
