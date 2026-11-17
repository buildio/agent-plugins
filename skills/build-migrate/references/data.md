# Data migration, independently of app migration

The application can often move first while using its existing reachable database. Record the chosen data source and write ownership explicitly. Migrating a queue consumer is an operational change even when no data is copied.

## PostgreSQL

1. Inspect the source version, extensions, roles, size, schema/migration history, write rate, dependencies and network/TLS requirements. Determine an acceptable outage and recovery point. Use disposable data for a rehearsal. For a large production database choose a replication-based design with engineering support rather than treating a long import as an instantaneous cutover.
2. Reuse or provision the intended **Schema To Go** instance within the authorized plan/budget. Set **`import_url` at creation** to the existing Heroku/Render/marketplace/RDS database so Build imports it. The source must be reachable with valid credentials and verified TLS. Inspect the current dashboard/provider interface or CLI help for the actual supported import parameter; do not invent `--import-url` syntax. If tooling cannot submit it, explain the exact dashboard operation needed.
3. Observe the import job's status and completion, then compare schema, migration versions, required extensions, counts and representative records: IDs, timestamps, nested metadata, foreign-key relationships, sequences and application reads. Do not expose connection URLs or user data in evidence. Byte totals/counts alone do not demonstrate preservation.
4. In add-on **Attachments → Attach to App**, attach as **`DATABASE`**, mapping the connection to **`DATABASE_URL`**. Confirm the actual injected key and intended endpoint securely. A manually set URL is possible but does not maintain the add-on attachment relationship. With Heroku **disable config-var sync before the next sync/redeploy** so it cannot restore the old URL.
5. Coordinate write freeze/replication catch-up and consumer ownership for the final switch. An initial import is a snapshot; it will miss subsequent source writes without catch-up. Verify the running process uses the new connection; copied config and an existing pool may still refer to the source until restart or redeployment. Inspect release hooks before changing or removing database variables, since the change itself can invoke migrations. Check readiness, representative CRUD and persistence through client recreation/restart where authorized. Remove only your test records.
6. Retain the source and recovery option. If target writes have begun, rollback may require reconciliation/replication rather than DNS alone. Do not destroy the source/add-on to repair a failed import.

## Other data

Render key-value, AWS caches/queues/object storage, filesystem uploads and Vercel marketplace services need their own compatibility/transfer plan; a PostgreSQL import does not migrate these. Preserve ordering/idempotency and establish one active consumer/scheduler owner. Keeping a third-party provider initially is a valid choice when reachable and within the user's scope.

For separately authorized store retirement, verify whether the selected action destroys the provider resource or only disconnects its application. Follow [source retirement](workflow.md#authorized-source-retirement); preserve requested frontend availability and report database readiness separately. A temporary mock store is appropriate only for an explicitly requested demo, with its data-loss/reset behavior made visible; it is not evidence that production data was migrated.

Do not weaken certificate/hostname checks to pass connectivity. Read current [add-on operations](https://docs.build.io/guides/addon-services/), [database management](https://docs.build.io/guides/databases-and-addons/) and [Schema To Go](https://docs.build.io/addons/schema-to-go/) documentation for supported interfaces and current plans/support terms. Involve Build engineering before production data transfer as the migration guides recommend.
