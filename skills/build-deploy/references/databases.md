# Database add-ons

Read for `node-postgres`, `node-mysql`, or an app that explicitly needs a managed SQL service. Do not provision a database for catalog apps whose contract uses browser or process memory. Custom apps use their own database runbooks and connection requirements.

## Provisioning and configuration

1. Inspect the intended app's current add-ons, attachments, config keys, and README. Reuse its intended database. Do not create another add-on because an attachment/config release is still pending.
2. Inspect current `addons:plans SERVICE -j` and the user's plan/budget constraints. Verify suitability, price and availability rather than assuming a default plan. Disclose the plan before creation and honor existing authorization; resolve an actual missing budget/plan choice. A fresh SQL deployment needs its required add-on within the authorized scope; unrelated upgrades/resources are outside it.
3. When creation is needed, use `addons:create schema-to-go:PLAN -a APP -j -n` for PostgreSQL or `addons:create ave-to-go:PLAN -a APP -j -n` for MySQL. Read installed help if flags change. Do not destroy/recreate an existing database to work around a failure.
4. Discover the connection variable the provider injected; a provider-specific name can differ from the app's expected `DATABASE_URL`. If the intended variable is missing, securely map the verified provider connection through CLI stdin. If it is already set, verify the intended database; do not overwrite a user-selected external database. See [CLI config handling](cli.md#configuration-without-secret-exposure).
5. For the catalog SQL apps, set `PUBLIC_ORIGIN` to the exact deployed HTTPS origin. Keep secrets out of Git, output, files, and reports. Their `DATABASE_CA_CERT`, when required, is a **file path inside the runtime container**, not an arbitrary path on the developer's host. Use authenticated provider CA delivery and a supported file mount, or include only the verified public CA certificate in the deployment image. Never include a private key or database password in source.
6. Wait for provision/attachment/config rollout, then test a verified connection and migrations. Startup migrations run before the HTTP listener; a database failure can therefore make the entire app unavailable. `RUN_MIGRATIONS=false` is for separately managed migrations, not a way to fake readiness. Do not modify an applied migration's checksum; add a new migration instead.

Local Compose tests require `npm run db:migrate` before optional seeding. Docker loopback points to the app container; Docker Desktop can reach a host database via `host.docker.internal`. `ALLOW_PLAINTEXT_LOCAL=true` is only for an explicitly local plaintext database via a non-loopback Docker name. Do not use it for a managed database.

## TLS diagnosis

Diagnose certificate-chain trust and hostname identity independently. Confirm the connection alias, CA configuration, certificate dates/chain, and endpoint hostname. Unauthenticated certificate inspection may aid diagnosis; it does not authenticate a trust anchor. A secure fix needs independently authenticated provider CA material **and** a supported certificate-valid endpoint/server name, or corrected provider certificates. Trusting the CA alone does not fix an absent hostname. Keep chain and hostname verification enabled; do not set `rejectUnauthorized:false`, disable identity checks, or install an untrusted presented CA as a shortcut.

If the connected interfaces cannot deliver those prerequisites, report the exact driver error and missing provider requirement. Treat ingress/domain state separately from the direct database diagnosis. Local integration success is useful isolation evidence, not proof of managed readiness.

## Verification

For the catalog SQL apps, verify `/healthz`, `/readyz`, `/api/tasks`, migrations, and a uniquely named record through create/update/complete/read/reload/delete. For custom SQL apps, select equivalent checks from their contract. Confirm persistence after a new client/page context; restart the hosted app only if that disruption is already authorized. Clean up only your own record, including after a failure. Never drop/reset user tables or overwrite existing fixtures to make a test pass.

The catalog integration suites use isolated namespaces, run migrations repeatedly, recreate clients, verify nested fields and namespace isolation, then remove their records. Use a temporary local test service for relevant integration checks, particularly after schema/connection behavior changes; inspect applicable existing results before repeating unaffected work. Local integration success does not replace managed readiness or persistence verification. Keep local and managed results distinct. Remove only the test containers/volumes you created after preserving required evidence.

## Official references

- [Add-on services and CLI lifecycle](https://docs.build.io/guides/addon-services/)
- [SchemaToGo](https://docs.build.io/addons/schema-to-go/)
- [AveToGo](https://docs.build.io/addons/ave-to-go/)
- [Database management / Open Dashboard](https://docs.build.io/guides/databases-and-addons/)
