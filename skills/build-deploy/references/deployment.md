# Deployment mechanics

Read for an authorized deployment or when a plan needs source/target details. For read-only requests, inspect existing state without staging, configuration changes, provisioning, deployment, or target-record updates. Respect explicit limits on local writes.

The helpers need a shell and Python 3.10+. Source deployment needs Git, network access to Build.io, and working Build/Git authentication. Use the app's documented runtime or Docker for relevant local checks; the CLI's Docker fallback also needs a running Docker daemon. A restricted environment can still support local planning, with unavailable live facts marked unknown.

## Resolve the selected source

For templates or Dockerfile apps, use `python3 <skill>/scripts/prepare.py <selection>` to inspect the selected directory. Prefix Python helpers with `python3` and resolve paths relative to this skill. Catalog discovery searches the current directory's ancestors; use `--repo` or `BUILD_EXAMPLES_REPO` for another checkout. `prepare.py --list` lists that catalog's current entries. Explicit Dockerfile app directories work without a catalog. Templates remain in their own repository; do not download a catalog implicitly.

Read the selected app's relevant repository instructions, README, Dockerfile, environment example, and maintained deployment records. Establish which local and live checks demonstrate the requested behavior. For an explicit `all`, resolve the current catalog entries, track each independently, and choose concurrency that fits shared resources and platform limits. Prove the path on one representative app before scaling uncertain work.

## Stage only the application

For a template or Dockerfile source deployment, create a temporary parent and run:

```sh
python3 <skill>/scripts/prepare.py SELECTION --stage TEMP_PARENT/app
```

The destination must be new. The helper omits common credential files, local runtime state, dependencies and generated output; it is not an exhaustive secret scanner. Inspect the source and staged contents for required assets and any remaining credentials before initializing app-only Git and committing source. Never push the catalog repository to an app remote. Use explicit paths for later required generated source; do not stage `.env`, dependencies, test output, or other apps.

For an existing native buildpack app, use an isolated app-only checkout or stage its manifests, lockfiles, Procfile, source and required assets with the same exclusions. `prepare.py` requires an app-local Dockerfile; do not add one merely to satisfy that helper. Preserve the source's working buildpack path.

Follow the app's native language tooling and deployment runbook. Run the relevant checks/build and tests needed to establish this source can run; use the app's Docker environment when a required runtime is unavailable. Catalog-specific commands and browser/storage contracts are in [template notes](templates.md). Custom apps keep their own contracts rather than inheriting task-board routes, fixtures, or a frontend toolchain.

For native buildpacks, inspect dependency installation, build/postbuild hooks, release commands and the web command separately. Preserve a working buildpack and Procfile instead of converting to Docker by default. A production npm install can omit TypeScript, Tailwind or other required build tools; when that explains a failure, include the needed development dependencies during the build (for example, `NPM_CONFIG_INCLUDE=dev`) and verify runtime pruning separately. Check that generated runtime assets, including postbuild outputs, reach the deployed image. A passing local build does not prove the platform ran the same lifecycle.

## Confirm and configure the target

Check the current logged-in account, intended team, app, and `apps:info.git_url` before reuse. Confirm saved target mappings against live identity and source context; avoid fuzzy matches to unrelated apps. Honor an explicit target. For a new target, use established team/region preferences; a sole available team requires no extra selection. Reuse existing resources and preserve formation unless the requested behavior requires an authorized change.

Use `apps:stacks:set dockerfile` for this Dockerfile deployment path. Obtain the HTTPS `web_url` and deployment Git URL from app metadata; do not derive the remote from its public hostname. Use existing Git authentication. Catalog server APIs and SQL apps require `PUBLIC_ORIGIN` set to the exact public HTTPS origin. Catalog memory backends require one instance/worker because each process has independent state. Inspect formation before treating transient old/new rollout overlap as configured replicas.

For managed SQL, follow [database add-ons](databases.md), including budget/plan checks, intended connection reuse, verified TLS, migrations, and readiness. Do not provision SQL for catalog apps whose contract uses browser or process memory.

For private images, establish a supported pull identity or credential-refresh path. An immutable digest still needs usable registry authorization for later deployments, replacements and scheduled starts. Check expiry and restartability before retiring the image source or its credentials.

## Optional demo backends

Add a mock or disposable backend only when the user requests a demo. Use explicit opt-in, synthetic accounts/documents and suitable visitor isolation; describe any intentionally shared state. Exclude real databases, object stores, email, payments and signing providers from the demo runtime, and make reset/persistence behavior visible. Preserve normal authentication and durable-storage behavior when demo mode is off.

Assign preparation, release migrations and runtime initialization deliberately. Initialize temporary services before accepting dependent requests, supervise child processes and clean up owned temporary state on shutdown. When startup needs a generated schema or other artifact, build and package it explicitly. Verify the complete demo under the intended resource limits; keep application-specific engines, snapshots and runtime flags in that application's runbook.

## Push and follow the rollout

Set the isolated checkout's Build remote to the confirmed `git_url` and push `main`. On rejection, inspect the specific transport failure and reconcile history where the remote supports it; use the canonical source repository and deployment metadata when Build fetch is unavailable, as described in [CLI troubleshooting](cli.md#cli-and-runtime-troubleshooting). Preserve the user's source repository and do not force-push a shared remote.

Record the pushed commit. Use `collect.py --app APP --expected-commit SHA --output EVIDENCE` or captured, sanitized CLI JSON to follow the matching build and release. Check that the new release is succeeded/current and the platform domain is ready, then verify the app independently. Do not attribute live results to that commit while an older release is still serving.

Use a rollout deadline suited to the platform, app, and observed progress. Keep waits short enough for useful updates and back off when unchanged. Investigate stalled state rather than issuing another provisioning/deploy command. CLI/runtime and database diagnostics are in [CLI operations](cli.md) and [database add-ons](databases.md).

## Requested resource retirement

Reuse explicit deletion authorization and preserve the user's availability requirements. Inventory the actual dependency graph, including databases, workers, schedules, disks, environment groups, registry credentials and exclusive image repositories on other providers. Confirm ownership and remaining consumers; stop consumers only within scope, preserving any frontend the user wants online, shared resources and agreed recovery copies.

When destruction is requested, use the provider's resource-deletion operation rather than only disconnecting a project or removing an attachment. Follow asynchronous deletion to a terminal state with a deadline, then verify authoritative absence and a fresh, fully paginated inventory. A permission error is not proof of deletion. Preserve accounts and integration installations outside scope, and record the resulting frontend/dependency state separately from historical successful checks.

## Confirmed mappings and cleanup

When the selected project maintains `deployments/build-targets.json`, preserve unrelated entries and update only confirmed app/team/region mappings during authorized deployment work. For catalog entries, its existing shape is:

```json
{"templates":{"react":{"app":"your-confirmed-app","team":"your-team","region":"us-east-1"}}}
```

Record the confirmed target even if later verification fails; never replace it with an unconfirmed name. Historical IDs, prices, statuses, and reports are evidence to recheck, not account defaults or authorization. Keep app details out of the skills repository's root README.

Preserve required evidence before removing owned temporary checkouts, generated helpers, browser environments, and isolated test containers/volumes. Retain the persistent CLI cache, source templates, app-local screenshots, maintained evidence, and intended hosted app/add-on resources. Do not globally prune Docker, stop unrelated processes, or remove another task's files.
