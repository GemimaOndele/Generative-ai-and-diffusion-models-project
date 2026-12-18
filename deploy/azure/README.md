# RoboCare Sentinel — Azure (RCS-91)

## Evidence — 17 December 2026

Primary technical production cloud environment in France Central, delivered as a SaaS application (users access the hosted service without local installation); **not a clinically qualified or clinical production system**. Render remains the MVP/preproduction environment and fallback.

- Dedicated group `rg-robocare-sentinel`, environment `cae-robocare-sentinel`, private Basic ACR `rcsreg5d564eeb` (admin disabled), user-assigned runtime identity `rcs-runtime-mi` scoped to ACR pull.
- App: https://robocare-sentinel.redcoast-3909ee01.francecentral.azurecontainerapps.io. Image commit `bb38a2722b117933f4f01ed601b9ed7f901f8b8f`, ACR build dd4 in 36 s, digest `sha256:9dbf15b8b9a2bd058da04f3753c22967e631d8d8d239394bd6c6f16266e27042`. Revision Healthy / Provisioned, HTTPS /healthz HTTP 200 alive, traffic 100%. Source commit CI 52/52 success.
- Startup: 10,000 pinned AI4I observations, synthetic multimodal lab 378 train / 126 test. Remote authenticated recipe 9/9 (login, role identity, dashboard, preference read, notifications); elapsed per complete recipe 374–698 ms. Not an inference latency, load, clinical, or accessibility benchmark.
- Initial snapshot: preferences reported memory_until_restart. Neon branch `rcs-azure-demo` created from main, database robocare, runtime role rcs_runtime. Read permissions, sequence USAGE, allowed preference column UPDATE, and denial of schema CREATE and neon_auth USAGE verified; Azure connection and durable roundtrip were not yet demonstrated in that initial snapshot. A subsequent RCS-94 controlled restart reported a PostgreSQL preference roundtrip and recovery in 18,522 ms; the currently active revision still needs to be tied to a fresh authenticated test.
- Hosted CPU assistant initially disabled. No GPU allocated; A100 quota 0. No live RCS-92/93/94 test results claimed. Render + Neon main remain the fallback.
- **Model inventory and Elias technical recommendation:** see [docs/azure_model_inventory.md](../../docs/azure_model_inventory.md). No model is currently attested as active on Azure; LFM2-350M is the existing CPU candidate in source, not a deployed inference proof.

## Build and configuration

Build with `docker build --platform linux/amd64 -f deploy/azure/Dockerfile .` or ACR build on the approved registry. Deploy an immutable digest, 1 CPU/2 GiB initially, min replicas 0, max 1, HTTPS ingress only, target port 10000. No GPU or dedicated profile until quota, cost and requirements are verified. Registry Basic and actual compute may consume student credit; no pay-as-you-go upgrade.

Set RCS_AZURE_APPROVED=yes and leave RCS_RENDER_APPROVED unset. If platform metadata CONTAINER_APP_NAME or CONTAINER_APP_ENV_DNS_SUFFIX is missing, set RCS_AZURE_EXPECTED_HOST from ARM's ingress FQDN; available platform metadata must agree. Gateway still checks exact origin and HTTPS. RCS_RENDER_ACCESS_KEY and RCS_PREVIEW_PASSWORDS_JSON contain generated independent private credentials; keep them in Container Apps secrets, never Git or logs. For database persistence, set RCS_POSTGRES_URL to a secret reference for the dedicated Neon branch and restricted role (not the owner; never paste credentials into GitHub). RCS_HOSTED_CHAT=off disables the optional hosted CPU assistant for initial isolation; enabling it requires startup and actual inference checks.

## Main-only deployment workflow (prepared, not activated)

`.github/workflows/rcs-azure-deploy.yml` is disabled unless repository variable `RCS_AZURE_DEPLOY_ENABLED=true`. No PR/fork deploy. A push to main changing runtime files or a manual dispatch from main can trigger it after activation. It authenticates to Azure using a short-lived GitHub OIDC token, builds the exact commit from a restricted archive, resolves the immutable digest, checks the existing healthy rollback image, promotes while preserving app configuration/secrets, and verifies health. On failed promotion it attempts to restore the previous image and leaves the run failed. It does not configure new secrets, databases or models, or prove functional or load acceptance.

Before activation, coordinate owner approval and merge #53 according to main protection. Create a dedicated deployment managed identity (not rcs-runtime-mi), federated subject `repo:GemimaOndele/Generative-ai-and-diffusion-models-project:ref:refs/heads/main`, issuer `https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`. Scope Container Registry Tasks Contributor and AcrPull to the existing ACR and Container Apps Contributor to the existing app; if CLI needs environment read, add Reader only on the dedicated environment. Never grant subscription-wide Contributor. Register repository variables `RCS_AZURE_CLIENT_ID`, `RCS_AZURE_TENANT_ID`, `RCS_AZURE_SUBSCRIPTION_ID` for that identity. Leave opt-in false until ready, and verify role assignments and consumption budget. First dispatch requires a healthy app already deployed by digest. Verify the GitHub run, image digest, nine roles, persistent roundtrip and assistant; record evidence in Jira. OIDC and live workflow run are not yet verified.

Microsoft references: https://learn.microsoft.com/en-us/azure/developer/github/connect-from-azure-openid-connect and https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/containers.

## Monitoring and rollback

Log destination currently none; bounded monitoring must be configured and cost reviewed. Keep Render and its Neon main untouched; Azure uses its own database branch. If promotion cannot be confirmed, verify rollback and use Render fallback. Do not remove dedicated resources or evidence without checking dependencies and authorization.


## Custom HTTPS domain — zero-new-spend assessment (17 December 2026)

**Decision: technically feasible without buying a certificate, but not configured.** Azure Container Apps supports a free managed TLS certificate for a custom hostname. This does not make domain registration free: use only a domain/subdomain already owned by the project or institution, and confirm the DNS provider has no incremental charge. If no suitable domain is already owned, retain the generated Azure hostname; do not purchase one for the soutenance.

Preferred low-change option: bind a dedicated subdomain such as `app.<existing-domain>` directly to this Container App. For a subdomain, Azure requires:
- a CNAME from the chosen hostname directly to the app's generated Container Apps FQDN (no intermediate CNAME/proxy);
- a TXT record named `asuid.<subdomain>` containing the Azure domain-verification value;
- successful domain validation and binding to an Azure-managed certificate.

If the DNS zone has CAA restrictions, allow DigiCert (`0 issue digicert.com`) for managed-certificate issuance/renewal. Azure requires public HTTP ingress reachable by DigiCert during issuance and renewal. The managed certificate itself is free and auto-renewed while its prerequisites remain satisfied. An apex/root domain uses A + TXT records instead; prefer a subdomain to avoid changing root-domain routing.

**No changes have been made to DNS, ingress, certificates, app configuration, or deployment.** Before proceeding, the domain owner must provide the existing hostname and authorize DNS changes; the Azure owner must confirm the target app/environment and any runtime/availability implications. Check current Azure budget/credit and DNS-provider pricing first. Keep the existing Azure-generated HTTPS URL and Render fallback until the custom hostname has a verified TLS status, HTTP-to-HTTPS behavior, authentication, and end-to-end application smoke test.

Microsoft procedure: https://learn.microsoft.com/azure/container-apps/custom-domains-managed-certificates


### Application gateway compatibility — 18 December 2026

The domain study in RCS-91 (#91, Jira comment 11133) identifies an additional application-side prerequisite. The Azure host validator in `src/rcs/render_gateway.py` accepts the native `*.azurecontainerapps.io` pattern and enforces exact host/origin conditions. A custom hostname is not currently an accepted replacement. A valid TLS certificate alone would not demonstrate application access. Defer DNS and custom-domain binding until after the defense; keep the native HTTPS hostname. A later change must use an explicitly configured exact origin/hostname, preserve the current fail-closed behavior, and pass host/origin, authentication, cookies, OAuth/redirection and end-to-end regression tests before promotion. No wildcard widening, DNS change or deployment is included here.
