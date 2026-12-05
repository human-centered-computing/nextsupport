# Isolated Java-only acceptance

Requires Docker, Node 26 and the existing local NextID/NextAI images and Qwen endpoint on localhost:8210. Uses a disposable synthetic NextID realm and a test-only support-ai fixture. No live institution profile, database or record is changed. No Python is needed.

```sh
# Existing NextSupport checkout:
docker build -t hcc/nextsupport:java-only-candidate .
# Companion NextDesign checkout:
docker build -t hcc/nextsupport-ui:java-only-candidate .
# Back in NextSupport:
node test/online/prepare.mjs
docker compose -f test/online/compose.yaml up -d
# Wait for the synthetic realm import to finish.
node test/online/check.mjs
NODE_PATH=/path/to/temporary/node_modules node test/online/browser.cjs
docker compose -f test/online/compose.yaml stop nextai
node test/online/check.mjs --outage
OUTAGE=true NODE_PATH=/path/to/temporary/node_modules node test/online/browser.cjs
docker compose -f test/online/compose.yaml down
```

Install Playwright outside product dependencies for the optional Chrome checks. Fixture credentials are public synthetic test data and must never be used in a real realm. `.runtime` is ignored. The suite verifies Java health/summary, 410 for retired ticket reads/writes, NextID boundaries, pinned answers, insufficient evidence and guide access during inference failure. The live acceptance suite in NextConfig also checks Harran OTP/SSO and actual footer clicks.
