# NextSupport

[English](README.md) · [Deutsch](README.de.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md)

> Product source and Docker packaging now live in this repository. Harran deployment configuration is loaded from NextConfig; Framework owns the specification. Local domain validation is recorded in the deployment runbook.
>
> [Source specification](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextSupport/README.md)

- **Independent product repository:** [NextSupport](https://github.com/human-centered-computing/nextsupport)

Product source and Docker packaging now live in this repository. Harran deployment configuration is loaded from NextConfig; Framework owns the specification. Local domain validation is recorded in the deployment runbook.

Independent support-ticket service and module interface migrated from the user-owned NextLife working copy. `service/` contains the Python API; `compose.yaml` supplies its own PostgreSQL, API and UI. Authentication stays enabled and uses shared NextID. NextLog and the portal are not startup dependencies.

Institution-specific runtime files and secrets are supplied by NextConfig under `harran.edu.tr/NextSupport`. Local PKCE/SSO/API checks passed on 30 November 2026. Source provenance is recorded in `../migration-provenance.json`. This is a local preparation, not a production release.

## Build and Docker run

```bash
docker build -t hcc/nextsupport:local .
# Institution configuration and one-command startup:
cd ../nextconfig/harran.edu.tr/NextSupport
./run.sh up -d --build
# After preparation, the equivalent Docker command is:
docker compose --env-file .runtime/deployment.env -f docker-compose.yml up -d --build
```

Source is fetched from the independent HCC repositories at revisions pinned by private NextConfig. Run the institution launcher rather than supplying demo passwords. TLS keys and credentials are runtime-only; human records stay in private databases. See `README.tr.md` for Turkish commands.

## Complete source-to-institution deployment

Clone the HCC `nextconfig` repository beside this product, then use its institution launcher. It fetches pinned product sources from HCC and builds images without any dependency on the previous NETXLIFE directory.

```bash
cd ../nextconfig/harran.edu.tr/NextSupport
./run.sh up -d --build
```

The canonical local URLs are `https://nextlife.harran.edu.tr` and `https://nextid.harran.edu.tr`. Initial local hostname and certificate installation requires the operating-system administrator step documented in NextConfig. Existing databases are preserved; changing a realm image does not overwrite an existing realm automatically.
