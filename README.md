[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextSupport


## Online support

NextSupport is the existing NextLife support module, implemented with **Java 25 LTS / Spring Boot 4.2** and **Angular 22 / NextDesign**. It uses shared NextID authentication and the existing NextAI `support-ai` agent. The service has no ticket database, Python runtime or notification worker.

Open `/nextsupport?help=new`. Shared footer links pass `module=<id>` so the current module is selected automatically. The catalogue covers all 49 current modules and is filtered by the user's institution and module permissions. Answers use approved, versioned guides and cite their sources. Missing evidence is stated explicitly. Guides remain readable when generation is unavailable.

Requests to `support-ai` impose a CONFIDENTIAL minimum so the local Qwen route cannot silently fall back to an external provider. Conversations do not create tickets and are not stored for reporting or training.

## Build and run

```sh
# Java 25
mvn -B -f java-support/pom.xml verify
docker build -t hcc/nextsupport:local .
```

Configure `NEXTSUPPORT_ISSUER_URI`, `NEXTSUPPORT_JWKS_URI`, `NEXTSUPPORT_INSTITUTION_ID`, `NEXTSUPPORT_AUDIENCE` (default `nextsupport-api`) and `NEXTSUPPORT_NEXTAI_URL`. The API listens on port 8197. Institution settings and private credentials belong in NextConfig.

- `GET /api/nextsupport/health`: Java service health, independent of inference.
- `GET /api/nextsupport/dashboard`: authorized module/guide counts; no ticket metrics.
- `GET /api/nextsupport/online/modules`: authorized modules.
- `GET /api/nextsupport/online/{module}/guides`: approved guide excerpts.
- `POST /api/nextsupport/online/{module}/answer`: evidence-grounded support.

## Retired ticket system

The owner authorized retirement of the previous ticket system and its records. Python API/worker code and PostgreSQL deployment dependencies have been removed. Old ticket, category, service and queue endpoints return **410 Gone** after authorization and direct users to online support. No ticket migration or ticket store is part of the Java service. Existing offline backups remain outside the active deployment.

[Harran configuration](https://github.com/human-centered-computing/nextconfig/tree/main/harran.edu.tr/NextSupport) · [Java-only operation](docs/JAVA-ONLY.md) · [Transition history](docs/JAVA-ONLINE-SUPPORT-PILOT.md)

## How a support answer is prepared

```mermaid
flowchart TD
    A["Receive a module support question"] --> B["Check institution and module permission"]
    B --> C{"Authorized, known module?"}
    C -->|No| D["Reject the request"]
    C -->|Yes| E["Find approved guide excerpts"]
    E --> F{"Evidence available?"}
    F -->|No| G["Explain that sources are insufficient"]
    F -->|Yes| H["Ask NextAI using the approved sources"]
    H --> I["Return the answer with its sources"]
```

[Support API](java-support/src/main/java/org/hcc/nextsupport/SupportApi.java) · [API tests](java-support/src/test/java/org/hcc/nextsupport/SupportApiTest.java)

This diagram describes the implementation in this repository. It is not a deployment or browser acceptance claim.
