# Retired ticket notification bridge

The owner authorized retirement of the ticket store and Python service on 2026-12-05. The Python notification worker and transactional outbox bridge were removed. NextSupport's source registration and producer client are retired in NextConfig; no support conversation generates a notification or ticket. Other NextNotify sources are unaffected.

Historical implementation is available in Git history. No worker, receipt key, database or producer credentials are required by the Java support service.
