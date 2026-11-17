# Build CLI operations

## CLI setup and authentication

Inspect the working CLI and existing login/configuration first. The bundled helper reuses a working installation and provides a persistent fallback; bootstrap only when installation or repair is needed:

```sh
python3 <skill>/scripts/bld.py whoami
python3 <skill>/scripts/bld.py apps:info -a APP -j
# If no working CLI is available:
python3 <skill>/scripts/bld.py --bootstrap
```

`--bootstrap` only installs/checks the CLI. It prefers working `BLD_BIN`, then PATH `bld`, then a cached official release. Downloads use verified HTTPS and check GitHub's SHA-256 asset digest when provided. Native startup failures can fall back to the matching Linux binary in Docker (`alpine:3.22`). The cache is a reusable tool installation, not a deployment workspace.

Other wrapper commands also select this runtime and can install/cache it when absent. For a request that excludes local setup or writes, use an already working CLI directly; report a missing tool rather than triggering installation.

- `BLD_BIN`: explicit executable path; a broken override fails instead of silently changing tools.
- `BUILD_CLI_VERSION`: optional official release tag; otherwise the first bootstrap selects the current official release and reuses its cache.
- `BUILD_SKILL_CACHE`: optional cache root; default is `${XDG_CACHE_HOME:-~/.cache}/build-skill`, with a `cli/` subdirectory.
- `--command-json`: print base argv for Python orchestration. Import `cli_command(cwd: Path | None = None)` when calling it from another helper. Pass argv lists to `subprocess`, never join them into shell code.

Docker receives stdin (`-i`), a writable mount of the selected working directory at `/workspace`, and the existing `.netrc` (or `_netrc`) mounted read-only. Place `--file` inputs under that working directory and use relative paths. The helper never reads or copies login contents. The fallback needs a running Docker daemon.

If `whoami` fails, distinguish CLI/runtime failure from missing authentication, repair the former where possible, and use supported native `bld login` for the latter. Browser authorization can require user interaction. Docker fallback login/logout/OIDC operations fail with an explanation because their account state would not persist safely with read-only credentials. Never print tokens or put them in arguments. Official [CLI installation/login guidance](https://docs.build.io/guides/cli/) covers platform installation and browser authorization; [official releases](https://github.com/buildio/cli/releases) provide the downloadable binaries.

## Create or reuse the intended application

Check current installed help before using flags. Typical Dockerfile setup commands:

```sh
bld whoami
bld teams:list -j
bld apps:info -a APP -j
bld apps:create APP -t TEAM -r REGION -j -n
# For a Dockerfile app:
bld apps:stacks:set dockerfile -a APP -n
```

Use `apps:info.git_url` as the deployment remote; do not guess a remote from the public hostname. From an isolated single-app Git checkout, set its `build` remote to that returned URL and push `main`. Only commit the selected app, its lockfiles, existing buildpack/Procfile or Dockerfile configuration, and generated source files that the app actually needs. Follow the existing repository instructions for source publication; do not force-push the user's source repository.

## Configuration without secret exposure

Set ordinary values such as `PUBLIC_ORIGIN` after obtaining the actual HTTPS `web_url`. Read app secrets through captured CLI JSON in memory. When setting sensitive config, send shell-formatted `KEY=value` lines through **stdin**, using `shlex.quote(value)` for the CLI's parser and `subprocess.run(..., input=...)`; do not interpolate values into a shell command, print them, or save them in the report. `config:set` reads stdin when no assignment arguments are given. Its JSON output can contain values too: capture and discard or sanitize it.

`config:list -j`, `config:get`, and build `source_blob.url` are sensitive output. Retain only required nonsecret metadata; strip credentials, config values, and signed URL query strings before storing logs or evidence. The helper is a CLI passthrough and does not sanitize arbitrary CLI stdout for callers.

Config edits can trigger release hooks, including migrations. A failed config release may coexist with an older current release that still serves traffic; correlate the operation before diagnosing the new source build. Verify the running process picked up changed values. Cached clients or database pools can retain old connections until an authorized restart; check process replacement and the affected behavior afterward.

Keep resource retirement within the requested boundary. Removing a database does not itself authorize stopping its frontend or creating a replacement. If the user keeps the frontend running, preserve that formation, remove retired connection settings within scope, and verify its disconnected-state behavior and honest backend readiness separately.

## Verify the expected build and release

```sh
bld builds:list -a APP -j
bld deployments:list -a APP -j
bld domains -a APP -j
bld ps -a APP
bld logs --source build --count 100 -a APP
bld logs --source app --process web --count 50 -a APP
bld logs --source app --count 50 -a APP
```

## CLI and runtime troubleshooting

- If the native CLI cannot start because of missing system libraries, prefer the supported Docker fallback over changing the user's library paths.
- For one-off execution or launcher errors, check command compatibility with the selected stack using installed help and current documentation. Do not modify the application image merely to make a diagnostic command work.
- If filtered logs are empty or contain the wrong source, try relevant broader filters and verify behavior independently through process timestamps and live checks. State any remaining log coverage gap.
- Verify formation changes through available readback, such as `apps:info.formation` and `ps`. An unsupported inspection route does not establish whether a separate mutation succeeded.
- Diagnose Git fetch and push failures separately before replacing working credentials. If the deployment remote does not support fetching, use the canonical source repository for history and Build metadata for deployed-source correlation.

For SQL startup failures, read [database deployment](databases.md): startup migrations may need a verified database connection before HTTP begins. Keep TLS verification and required migrations enabled.
