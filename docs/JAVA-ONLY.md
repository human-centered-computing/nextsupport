# Java-only NextSupport

The owner authorized the removal of the former records/ticket runtime on 2026-12-05. NextSupport now runs one Java 25 / Spring Boot API and the existing Angular/NextDesign UI. Python API, worker, runtime dependencies and CI are removed. No database is provisioned or mounted.

Online assistance, per-module authorization, versioned guides and the existing support-ai agent remain unchanged. Old ticket/category/service/internal endpoints return authorized 410 Gone responses; no synthetic empty ticket queue is presented. The dashboard reports only authorized module/guide counts. The UI contains no ticket form, history link or ticket API client.

NextConfig retires the support notification source and producer, removes active PostgreSQL service definitions and excludes NextSupport from future legacy database migration. Retired data volumes and verified offline backups are not mounted by Java; other modules' databases and notifications are unaffected. Prior checkpoint notes describe transition history and are superseded by this document.

Verify with `mvn -B -f java-support/pom.xml verify`, the root `Dockerfile`, and the Node-only isolated acceptance suite in `test/online`.
