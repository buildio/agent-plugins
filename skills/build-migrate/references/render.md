# Render → Build

Source: [Build's Render migration guide](https://docs.build.io/migrate/render/). There is **no `render.yaml` importer** or direct Blueprint equivalent. Recreate service settings once.

Inventory `render.yaml` and dashboard-only settings: public web, background workers, cron schedules/timezone, private services, managed Postgres/key-value, disks, environment groups, build/start commands, health checks, auto-deploy and service dependencies.

Preflight the actual target account's private-service and scheduling controls before paid recreation. Confirm permission to create the required private endpoint and keep public ingress disabled. An immutable public hostname cannot replace a private service; a denied control is an account/interface finding, not proof that Build universally lacks the capability.

| Render source | Build target |
| --- | --- |
| Public web service | `web` process in the application |
| Worker belonging to that app | Registered worker process for the selected deployment method |
| Cron job | One-shot app process plus configured schedule |
| Independent/private service | Separate Build app with private networking |
| Environment group | App config vars, repeated only across apps that need them |
| Managed Postgres | Schema To Go; migrate data separately |
| Key-value store | Suitable managed add-on or retained external service after compatibility check |

Connect the repository to the target app and choose its existing buildpack or Dockerfile. Preserve distinct build/run commands. Translate only processes that belong to one application into its Procfile; preserve private DNS/service URLs using discovered target endpoints. Procfile cron entries do not themselves register schedules. Copy variables securely by stage; defer database connection strings until provisioned unless intentionally keeping external data.

Deploy web at one dyno and verify health/routes and private dependencies. Workers stay off until intended jobs and stores are confirmed. Inspect persistent disk use: a container filesystem is not a portable Render disk; choose suitable persistence or a retained object store.

For registry-backed services, verify image pulls remain usable after credential expiry and on later worker or cron starts. Establish a supported refresh or identity strategy rather than validating only the first deployment.

Read [data migration](data.md) for importing Postgres and attaching as `DATABASE`. Provisioning a replacement instance does not recreate source rows without the import. Keep Render running through verification and DNS cutover.

When source retirement is explicitly requested, use the [complete dependency graph and absence checks](workflow.md#authorized-source-retirement). Include environment groups, registry credentials and any exclusively owned image repository outside Render, as well as services and stores.

Acceptance examples: submit a report, verify one worker creates its artifact, rerun the schedule without duplicating the same period's job, verify private renderer cannot be reached publicly, and confirm report IDs/status/artifact relationships survive database migration.
