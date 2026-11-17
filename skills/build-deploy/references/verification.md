# Verification and reporting

Read for deployment validation, relevant health investigation, or evidence handling. Choose checks from the selected app's README/runbook, acceptance criteria, and changes. Task-board routes and fixture behavior below apply to the catalog examples; custom apps keep their own contracts. Read-only status/log requests do not authorize test mutations. Honor explicit limits on local writes when collecting diagnostic evidence.

## HTTP and platform state

When evidence files are in scope, use `python3 <skill>/scripts/verify.py URL --output PATH` for the task-board templates and the Nginx static site. It sends HTML-compatible Accept headers, expects `/`, `/healthz`, and `/readyz` to pass, and a missing asset to return 404. Backend APIs additionally use `--tasks` to check the task listing's structure without saving task contents. For custom apps, override with repeated `--check /path=STATUS` options matching that app's contract, or use its existing probes. The HTTP requests are read-only, but the helper requires an output file; for a request that excludes writes, inspect equivalent captured HTTP responses without the helper. HTTP checks do not establish browser functionality.

Python's CA bundle can differ from the OS bundle. The HTTP helper can retry through system curl with TLS verification retained. Distinguish a local client trust-store problem from a verified provider certificate or application failure. Do not use insecure flags to produce a successful result.

The helper caps response bodies at 2 MiB in both clients and ignores user curl configuration during fallback. Use the app's download/browser harness for larger artifacts, and keep credentials or signed tokens out of probe URLs and `--check` paths.

When saving evidence is in scope, use `python3 <skill>/scripts/collect.py --app APP --expected-commit SHA --output EVIDENCE` to collect Build app/build/release/domain metadata, processes, and logs; add `--addons` for SQL. The collector removes known credential/config fields, the structured `user` field, source download URLs and recognized sensitive log patterns; it does not generally anonymize application payloads or personal data. Review the app's log format before persisting evidence. For sensitive or unsupported formats, capture CLI output in memory and redact it before writing or sharing instead of using the collector's automatic log files. CLI passthrough output is not inherently safe: capture sensitive `config` output in memory and never print it.

Correlate the pushed commit with its build. Check current release and domain state, then live behavior. An older current release may keep serving during rollout; wait for the selected source to be live before attributing screenshots/results to it. A platform `succeeded` state plus HTTP failure remains a failed verification. Do not treat overlapping old/new process entries as configured scaling without inspecting formation and waiting for turnover.

Report frontend availability and dependency readiness separately. A deliberately disconnected backend can have an unavailable readiness response while the requested frontend serves a useful page. Do not make readiness falsely succeed or call database-backed features healthy just because that page returns 200.

## Resource limits and restartability

For a new runtime, embedded service or meaningful memory change, exercise cold startup and a representative heavy workflow under the target CPU/memory limits. Include supervisors, child processes, initialization/compilation peaks and temporary services in the budget. Record measured peak and OOM events where available; label local measurements separately from hosted observations. Larger local limits and idle health checks do not establish fit. Repair within the authorized resource class/budget; an uncovered paid upgrade needs a user decision.

Verify authorized process replacement or equivalent fresh-start evidence when changed initialization, image access or configuration requires it. Confirm registry credentials remain usable for later pulls, not only the first deployment. Choose affected checks rather than restarting an unrelated production service for routine verification.

## Browser tests

Use browser checks when required by the runbook or needed to verify user-facing behavior. Prefer the app's installed harness or an available browser tool. If installation is needed, use a temporary/isolated environment rather than a new runtime dependency in the app. Do not substitute generated mockups for screenshots of a rendered app.

For Ruby/Python/Go, their documented browser commands accept `BASE_URL` and use installed Chrome/Chromium via `BROWSER_PATH` where needed. The Node backend accepts `BASE_URL` in its Playwright config. Nginx uses its Python browser checks with `BASE_URL`; verify the landing page, assets, navigation and responsive layout without task CRUD. For JavaScript frontend templates whose Playwright configs start a localhost server, make a temporary config that uses the deployed URL and disables `webServer` rather than editing the committed config. Keep dependency resolution working by using the staged app's installed Playwright.

For catalog task-board deployments, verify the applicable contracts:

- Page and referenced assets load without page errors; missing assets remain 404.
- Create a unique task, edit it, mark it complete, and check the selected persistence behavior. Backend data survives reload; browser-memory data resets. Delete only your backend test task, including in failure cleanup.
- Next.js, Nuxt and SvelteKit keep unknown routes 404. TanStack, Nuxt and SvelteKit serve direct `/about` and their return links correctly.
- Desktop and mobile layouts have readable task controls and no horizontal overflow. Capture screenshots when useful for the report.

For a custom app, cover the requested user journeys and relevant routes rather than adding task CRUD or catalog fixtures. Do not claim browser success if only HTTP probes ran. If browser setup is unavailable, state the missing coverage and continue diagnosing any other failures independently. Once relevant checks pass, broaden or repeat them only for new changes, failures, or unresolved concerns.

For SQL, also verify migrations, readiness and CRUD persistence after recreating a client/page context; see [database deployment](databases.md).

For a requested demo, check the opt-in boundary, session/account creation, actual sample assets, reload/reset behavior, visitor isolation where promised, and the complete user journey with mock delivery. Confirm real external services are excluded, and that disabling demo mode restores normal access rules. Distinguish handled placeholder/backfill requests from failed scripts, uncaught errors or broken workflow; report observed gaps accurately.

## Evidence and cleanup

Update maintained deployment records in place according to the project runbook. Create a separate report only when requested or required. When new run artifacts are useful and authorized, use the project's documented evidence location. Preserve prior run artifacts. Include app/URL, source commit, build/deployment IDs and current status, significant local/live checks, database/add-on readiness when relevant, log locations/coverage, and blockers/fixes. Source blob URLs and credentials do not belong in evidence.

Confirmed target mappings and cleanup details are in [deployment mechanics](deployment.md). Read-only inventory, plan, status, and log requests leave those records unchanged.
