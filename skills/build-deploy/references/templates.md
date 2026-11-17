# Template routing

Read when deploying a catalog template. These notes describe known catalog contracts, not requirements for arbitrary Dockerfile apps; the selected app's current README and files determine exact behavior and commands.

Resolve IDs from the selected repository's current `examples.json`, not a frozen copy of the apps. For catalog names, `prepare.py` discovers a catalog in the current directory's ancestors or accepts `--repo` / `BUILD_EXAMPLES_REPO`. The skill repository does not contain application templates. Request a catalog path when it is needed; do not download it implicitly. Explicit Dockerfile app directories work independently of a catalog. The aliases below are convenience names only: they are available when their target ID exists in the selected catalog.

## JavaScript / TypeScript frontends

| ID | Aliases | Design / production behavior | Storage |
| --- | --- | --- | --- |
| `react` | `reactjs` | React + Vite; `dist/`, HTML navigation fallback | Browser memory |
| `nextjs` | `next`, `next.js` | App Router static export; `out/`, unknown routes stay 404 | Browser memory |
| `tanstack` | `tanstack-start` | TanStack Start SPA; `.output/public/`, HTML navigation fallback, `/about` route | Browser memory |
| `solidjs` | `solid`, `solid.js` | Solid 1.x + Vite; `dist/`, signals/memos | Browser memory |
| `vue` | `vuejs`, `vue.js` | Vue + Vite; `dist/`, HTML navigation fallback | Browser memory |
| `nuxt` | `nuxtjs`, `nuxt.js` | Nuxt static generation; `.output/public/`, direct `/about`, unknown routes stay 404 | Browser memory |
| `svelte` | `sveltejs`, `svelte.js` | Svelte + Vite; `dist/`, HTML navigation fallback | Browser memory |
| `sveltekit` | `svelte-kit` | SvelteKit static adapter; `build/`, direct `/about`, unknown routes stay 404 | Browser memory |

All eight restore fixtures on reload. Use the selected README's Node/npm version and app-local lockfile. Common commands are `npm ci`, `npm run check`, `npm test`, `npm run build`, and the supplied Playwright tests; select the required/relevant checks from that app's runbook and deployment changes. Production uses an app-local static Node server, including Next.js, Nuxt and SvelteKit; do not switch these templates to SSR/buildpack assumptions.

TanStack's static fallback requires an HTML navigation request: `Accept: */*` alone can return 404. Send `Accept: text/html` for page probes. Missing JS/CSS must remain 404.

## Backend APIs

| ID | Aliases | Runtime / native tools | Storage |
| --- | --- | --- | --- |
| `ruby` | `sinatra` | Ruby, Sinatra/Puma, Bundler/Rake; Ferrum browser tests | One process's memory |
| `python` | `flask` | Python, Flask/Gunicorn, pinned pip requirements; unittest/Playwright Python | One worker's memory |
| `go` | `golang` | Go standard-library HTTP server; native vet/test/race/build; separate chromedp browser module | One process's memory |
| `rails` | `ruby-on-rails` | Ruby on Rails/Puma, Bundler/Rake | One process's memory |
| `java` | `spring`, `spring-boot`, `springboot` | Java, Spring Boot, Maven | One JVM's memory |
| `node` | `nodejs`, `node.js` | Node standard-library HTTP server; npm scripts, native tests, Playwright | One process's memory |

These use plain JavaScript UIs without a frontend build. Only the Node template requires Node.js/npm; preserve the other backends' native workflows. Reload retains changes; process restart/redeployment restores fixtures; replicas have independent lists. Keep one instance/worker. Follow each README's environment instructions. Node's npm start/dev commands load `.env` explicitly; the other backends require exported variables. Set the deployed `PUBLIC_ORIGIN` to its exact HTTPS origin.

Ruby uses the locked bundle. Python uses its virtual environment and fully pinned requirements, with `--no-deps` plus `pip check`; Gunicorn needs Linux/macOS or Docker/WSL. Go embeds the allowed UI assets into its binary and has no third-party runtime modules. Its race detector requires a supported platform/C compiler; browser dependencies belong to `tests/browser`, not the runtime module. Their native browser tests accept `BASE_URL` and can target the deployed app while cleaning only their own task records.

## Static site

`nginx` (aliases `static`, `static-site`) serves a plain HTML/CSS landing page with Nginx. It has no task API, JavaScript build, or database. Use the app's Docker checks and browser tests; verify `/`, `/healthz`, `/readyz`, referenced assets and links, unknown-route 404s, and desktop/mobile layout. Nginx honors injected `PORT` through its configuration template. Its README owns the exact commands. Do not run task CRUD checks against this template.

## Database-backed Node.js apps

Catalogs that include `node-postgres` (aliases `postgres`, `postgresql`, `pg`) or `node-mysql` (aliases `mysql`, `mariadb`) use external PostgreSQL or MariaDB/MySQL storage. Read the app's own README and [database deployment](databases.md). Their Docker image can run migrations before listening; local Compose services provide isolated verification rather than a managed production database. Preserve persistence checks and database readiness independently from HTTP/build status.

## Source, screenshots, and customization

Each app's README is authoritative for its current version, port, exact commands, API behavior, and configuration. Each template must remain standalone after copying; no root launcher or another template is required. Preserve its app-local `docs/screenshot.webp` and lockfiles. Required generated framework source may change during builds; inspect it before committing explicit files.

Only if the user requests UI changes, consult the current repository's brand guide or design notes. Otherwise preserve the template's existing assets, typography, layout and framework styling. Do not redesign the app merely because deployment was requested.
