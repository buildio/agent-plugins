# Migration workflow

## Establish the baseline and target

Inspect the selected app's instructions, build/run commands, runtime versions, process definitions, release commands, schedules, health routes, config key names, storage, networking and integrations. Map source services to Build apps/processes/scheduled jobs or retained dependencies. Include source account/app, Build team/pipeline/stage/app, data endpoints and write/consumer ownership. Reuse maintained records rather than creating a parallel inventory format.

Run relevant documented local checks and prove one representative request or business workflow before broad conversion. Use isolated data and side-effect sinks. For repeated exercises, keep the baseline intact and start from a fresh app copy or worktree. Preserve app-local dependencies, lockfiles, migrations, schema, assets and representative records with their metadata and relationships.

Choose the intended target per environment, using staging for rehearsal where available. Follow the [Heroku integration path](heroku.md) when suitable, or its manual native-deployment path when selected by the user or required by the available interface. Reuse existing buildpacks or Dockerfiles and bind HTTP to `0.0.0.0:$PORT`. Preserve runtime requirements instead of introducing unrelated upgrades.

Before paid recreation, verify both the destination's supported controls and the current account's permissions for required private ingress, service discovery and schedules. A public web deployment does not establish those capabilities. Keep private boundaries intact; report a scoped permission failure without assuming a platform-wide limitation.

## Make process ownership real

Buildpacks detect Procfile process types. Dockerfile deployments derive only `web` from Docker `CMD` and ignore Procfile process metadata. A Procfile may catalog extra commands, but register those processes through supported Resources controls or separate apps and verify the running formation. See [Docker process behavior](https://docs.build.io/guides/deploying-applications/#35-containerdocker-deployments).

Configure schedules explicitly: a Procfile entry does not schedule a job. When supported scheduling is unavailable, a simple application-owned clock can be suitable if single-instance ownership, lifecycle handling, downtime and rolling-overlap behavior are understood. A supervisor running clock and web on one dyno needs explicit lifecycle handling. Keep services separate when their lifecycle or private network boundary requires it.

Copy config securely and preserve development/preview/staging/production boundaries. Defer database URLs unless intentionally retaining the external database. Start web at one dyno unless the source/target requires a different formation. Leave workers and schedules stopped until the intended queue, database and side effects are confirmed; establish one active consumer/scheduler owner before enabling them.

## Deploy, observe and repair

Use applicable `build-deploy` guidance when available; otherwise consult installed `bld` help and current official deployment documentation. Confirm the authenticated account and target, isolate the deployment Git context, and correlate the intended revision/sync activity with the actual build and release. Do not push a parent monorepo to deploy one app.

For each asynchronous sync, import, build or rollout, identify its producer, progress signal/ID, terminal states and an operation-appropriate deadline. Poll with bounded backoff. Investigate unchanged progress rather than repeatedly launching work or creating duplicate resources. Diagnose ordinary errors and timeouts, then repair or retry within scope. Bound retries by evidence, cost and recovery risk; stop dependent actions when access, a deliberate guardrail, a required decision or a reached deadline prevents safe progress. Identify the exact remaining step, including dashboard-only operations.

Verify config keys and stage, actual formation, readiness, routes/assets/auth, relevant private dependencies and logs. Exercise provider-specific behavior and a representative business workflow. Test writes only with isolated data or specifically authorized test records. Use affected checks first; broaden them for observed failures or migration risks, and stop repeating checks once the result is supported. Record whether parity used source data, migrated data or neither. A build result cannot prove data preservation.

Verify configuration changes in the running process. Updating or removing variables can trigger release hooks, and an older release or cached database pool may continue serving. Distinguish the config write, resulting release and active runtime; restart within scope when needed, then check the intended routes and dependencies.

For private images, verify the next restart or deployment can still pull the image. Record credential lifetime and a supported refresh or workload-identity strategy; an immutable digest does not keep expired pull credentials usable.

## Requested demonstrations

A requested mock backend is a separate demo outcome. Use explicit opt-in, synthetic data, suitable visitor isolation, visible reset behavior and isolated external credentials so demo actions cannot send real mail or use production storage or signing services. Check cold startup and the full workflow under the target resource limits. Temporary state does not establish durable migration parity or satisfy a missing private-network boundary.

## Cut over with a usable recovery path

Prepare domain/TLS checks, DNS changes, health/error thresholds and the rollback decision before an authorized cutover. Establish application parity and data readiness; coordinate final writes and disable duplicate consumers/schedules before enabling their target counterparts. Keep the source available through verification.

An initial data import misses later source writes without catch-up. Once target writes begin, routing back to a stale source database can lose or split data; rollback may require reconciliation or replication. Do not describe DNS reversal alone as a safe data rollback. Source decommissioning is separate from a successful application or DNS migration and follows its own authorized scope.

## Authorized source retirement

Reuse explicit teardown authorization and its boundaries. Inventory the actual dependency graph: apps, workers, schedules, databases, disks, environment groups, registry credentials and exclusive image repositories, including resources on another provider. Verify ownership and remaining consumers before deletion; matching name prefixes alone are insufficient. Stop authorized consumers before their dependencies, preserving shared resources and any agreed recovery copies.

Database removal does not imply frontend shutdown. If the user keeps the frontend, retain it and verify its disconnected behavior separately from database readiness. Keep accounts, workspaces and integration installations unless their removal is included in scope.

Use the provider's resource-deletion operation when destruction is requested; disconnecting a project or removing an attachment may leave the resource running. Follow asynchronous deletion to a terminal state with a deadline, then verify authoritative absence and fresh, fully paginated inventories. An authorization error is not absence, and a successful delete command alone is not completion. Record retained dependencies and the target's resulting state separately from historical migration acceptance.
