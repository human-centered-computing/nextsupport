# Isolated online support acceptance

Use only synthetic identities. This stack uses separate ports, a separate NextID realm/database, a separate NextAI registry with **only** the existing approved local Qwen route and a synthetic test-only `support-ai` fixture, and no support database. It does not change the running institution services. The fixture is never applied to the live NextAI registry; the institution uses its existing `support-ai` profile. The legacy API proxy points to the existing Python service for read-only continuity checks; never create a ticket from the acceptance suite.

Prerequisites: Docker; existing local images `nextid:harran-local`, `hcc/nextai:harran-local`; approved Qwen3 8B at localhost:8210. Build the two candidate images from the existing NextSupport and NextDesign worktrees:

```sh
docker build -f Dockerfile.java -t hcc/nextsupport:java25-pilot .
# In the companion NextDesign worktree:
docker build -t hcc/nextsupport-ui:pilot .
# Back in NextSupport:
python3 test/online/prepare.py
docker compose -f test/online/compose.yaml up -d
# Wait for identity import to finish before tests.
python3 test/online/check.py
NODE_PATH=/path/to/temporary/node_modules node test/online/browser.cjs
docker compose -f test/online/compose.yaml stop nextai
python3 test/online/check.py --outage
OUTAGE=true NODE_PATH=/path/to/temporary/node_modules node test/online/browser.cjs
docker compose -f test/online/compose.yaml start nextai
# Rollback rehearsal: remove only this isolated stack.
docker compose -f test/online/compose.yaml down
```

The browser script uses local Chrome via Playwright. Install Playwright outside the product dependencies. Synthetic credentials are intentionally public fixtures and must never be used in a real realm. `.runtime` is ignored. All ports bind loopback. No institution credentials, raw user conversations, or database exports belong in this directory.

The test-only workspace fixture mirrors the agent API contract. It is not a production profile migration. Real Harran agent/OTP/footer acceptance is recorded in NextConfig's `NextSupport/deployment/ONLINE-SUPPORT.md`. The homepage leaves module selection open; module/footer links preselect their supplied context.
