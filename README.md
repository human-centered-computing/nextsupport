# NextSupport

[English](README.md) · [Deutsch](README.de.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md)

> The implementation and local Compose project currently remain in the Framework; standalone source transfer and validation are separate work. This repository does not claim a working deployment.
>
> [Source specification](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextSupport/README.md)

- **Independent product repository:** [NextSupport](https://github.com/human-centered-computing/nextsupport)

The implementation and local Compose project currently remain in the Framework; standalone source transfer and validation are separate work. This repository does not claim a working deployment.

Independent support-ticket service and module interface migrated from the user-owned NextLife working copy. `service/` contains the Python API; `compose.yaml` supplies its own PostgreSQL, API and UI. Authentication stays enabled and uses shared NextID. NextLog and the portal are not startup dependencies.

Institution-specific runtime files and secrets are supplied by NextConfig under `harran.edu.tr/NextSupport`. Local PKCE/SSO/API checks passed on 30 November 2026. Source provenance is recorded in `../migration-provenance.json`. This is a local preparation, not a production release.
