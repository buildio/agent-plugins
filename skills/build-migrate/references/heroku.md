# Heroku → Build

Source: [Build's Heroku migration guide](https://docs.build.io/migrate/heroku/). Prefer account integration and live app sync; conventional Heroku buildpack apps normally need no code changes.

Honor a requested CLI/API workflow and reuse working authenticated interfaces. Request browser authorization only when the selected supported operation actually requires it.

## Native integration and sync

- Inventory the Heroku app per environment, pipeline stage, stack/buildpacks, Procfile, release command, formation, add-ons, config key names, domains and scheduled/worker activity. Verify any source account/app association before syncing.
- In Build account Settings, connect/authorize the Heroku integration once per account. OAuth may need the user; do not emulate it with copied credentials.
- Create/select the Build app with the intended team, pipeline and stage. Matching names help pairing but are optional. In app Settings → Configure Sync explicitly pair source and destination.
- For the initial sync select everything except **Releases** and **Images**, then Create and trigger sync. Observe Latest Activity until completion; typical duration is two to three minutes per environment, not a guarantee.
- Sync remains live through Heroku change notifications. Inspect active sync selections before subsequent deployments/config edits; do not accidentally fight the source of truth.
- Synced dynos start at zero. Scale **web** to one and verify routes, runtime, config key presence, correct stage, release behavior and external connections. Leave workers/scheduled jobs off until queue ownership is intentional. A worker connected to the copied production database can process real jobs.
- Retry sync to repair incomplete transfers when justified by activity evidence. Start with staging, then repeat for each environment as a separate source/Build app pair.

## Manual native deployment when selected

If the user selects manual deployment or native integration is unavailable, deploy an app-only checkout through supported CLI/API and Git interfaces. Preserve the source buildpack, runtime, lockfiles, release command and Procfile rather than forcing Docker conversion. Copy intended config securely, inspect release-hook effects on any retained database, and verify the exact source, actual formation and business workflow. Keep consumers stopped until ownership is confirmed. Record this as manual application migration; it does not demonstrate account integration, automatic sync or data import.

## Data and cutover

Sync and manual config copying transfer connection settings, including `DATABASE_URL`, **not database rows**. Initial validation therefore uses the Heroku database unless explicitly changed. A release migration can also mutate that shared database: inspect release hooks before deploying.

Use [data migration](data.md) for Schema To Go with `import_url`, attach as `DATABASE`, then **stop syncing config vars before redeploying** or the next sync can restore the Heroku URL. Verify that a subsequent sync cannot undo database attachment/configuration. For large production datasets plan replication with engineering support.

Cut over DNS after parity and data readiness. Keep Heroku available for rollback, accounting for new writes after a database switch.

For separately authorized app/add-on removal, follow [source retirement](workflow.md#authorized-source-retirement), including dependent Build apps that still use the Heroku database.

Acceptance examples: web responds on Build with the intended config/stage; a test ticket retains its ID, timestamps and customer and nested metadata after data move; one authorized worker processes only an isolated test job; config sync no longer replaces the target database URL.
