# AISX MCP Guard v2
Production-oriented reference implementation; synthetic data only until acceptance tests and security review pass.

## Local run
Copy `.env.example` to `.env`; `docker compose up --build`; browse http://localhost:8000. Public demo performs a fixed live MCP call without an API key. For both apps concurrently change the second host port to 8002. Do not expose the Compose MCP service.

## Enterprise identity
Configure a single-tenant OAuth/OIDC provider (e.g. Microsoft Entra ID): register an API, expose an audience, create application roles `AISX.Analyst` and `AISX.Admin`, assign users/groups, require assignment, configure issuer, audience and HTTPS JWKS URL exactly as in provider metadata. Register a separate public client with authorization code + PKCE or use your existing enterprise client to obtain an API access token. Paste only the access token into the local UI; no browser login flow is included. The API validates RS256 signature, issuer, audience, required expiry/issued-at/subject and roles. Shared tokens removed. Configure MFA and conditional access at the provider. Never send ID tokens. Do not configure a generic audience shared with other APIs. Test revocation/expiry and role mapping with your provider.

## Cloud demo (Render)
Push this folder to a separate GitHub repo, open https://dashboard.render.com, choose New > Blueprint, connect repository and select render.yaml. Review paid Starter plan and approve charges yourself. Supply identity values or placeholder HTTPS URLs to leave enterprise endpoints unavailable; do not add an LLM key to a public demo unless you intend authenticated paid usage. Render assigns a public HTTPS URL; open it and click Run public MCP demo. The MCP subprocess listens on loopback only. Run `curl -f https://YOUR-HOST/health` and `curl -f -X POST https://YOUR-HOST/demo -H 'Content-Type: application/json' -d '{}'`. Verify `/tools` without token returns 401. The public demo is fixed, synthetic and does not use the LLM. No hosted deployment has been performed here.

## Validation
`pip install -r requirements-dev.txt`; `python -m pytest -q` runs unit and real SDK integration tests. `python -m pytest -q -m 'not integration'` runs unit tests only. CI runs both plus dependency audit and Docker build. No skipped integration test is treated as a pass. Use `pip-audit` and image scanning before release; lock dependencies after resolving approved versions.

## Security boundaries
Fixed administrator-controlled server registry; no client URLs. MCP transport host validation, private network or loopback, non-root container, Compose read-only filesystems, bounded execution, global per-process rate/concurrency limits, strict browser CSP, validated tool input, role checks and subject-based audit records. Public demo does not accept arbitrary tool calls. AI responses are untrusted; Guard reviews are advisory only. No credentials or real data in sample documents. SQLite audit is local and ephemeral on Render; use external durable audit storage, distributed rate limits, managed secrets, TLS/mTLS between distributed services, per-tenant isolation, centralized monitoring and independent penetration testing before enterprise rollout. Public edge protection and billing quotas must be configured at hosting/provider level. No compliance certification implied.
