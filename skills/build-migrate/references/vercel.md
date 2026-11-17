# Vercel → Build

Source: [Build's Vercel migration guide](https://docs.build.io/migrate/vercel/). Next.js deploys from the same repository; persistent processes replace the invocation runtime.

Inspect the framework version and config, route handlers/API routes, Functions/Fluid Compute, edge middleware, Cron, Workflows, preview/development/production env scopes, `vercel.json`, redirects/rewrites/headers, caching/ISR, images, storage and marketplace integrations.

| Source behavior | Target implementation |
| --- | --- |
| Pages and static assets | Existing framework build and web serving |
| Request Functions / Fluid Compute | Routes served by a persistent web process |
| Durable/long-running background work / Workflows | Worker with durable state, retry and idempotency semantics |
| Vercel Cron endpoint invocation | Scheduled one-shot application process |
| Edge middleware/platform behavior | Verify framework runtime support or implement equivalent app/platform behavior |

`next start` does not apply `vercel.json`; move its redirects, rewrites and headers into framework/application configuration and verify them explicitly. Existing framework API routes may already run unchanged under `next start`; do not rewrite every route gratuitously. Remove Vercel-only runtime assumptions. For dynamic routes use a server build, not static export. Confirm a supported runtime for middleware/framework features before promising parity; consult support where uncertain. Code that relied on invocation time limits, lifecycle/background hooks or invocation-local state needs explicit process ownership. Avoid substituting in-memory state for durable workflow state.

Create/select the Build app, repository, stack/buildpacks or Dockerfile; record the web and background commands in a Procfile. Buildpacks detect these types; Dockerfile deployments run only `CMD` as web unless additional processes are separately configured. Verify the actual formation. When no supported scheduler interface is available, consider an application-owned clock only with explicit single-instance ownership, lifecycle, downtime and rolling-overlap behavior. A scheduled job runs an application command to completion; it is not merely a timer calling the old function URL. Configure the schedule separately. Preserve auth and idempotency for any public cron endpoint retained for compatibility.

Copy config securely into separate pipeline stages; preview values must not leak into production or vice versa. Check browser hydration/assets, dynamic APIs, middleware, caching/revalidation, images and configured redirects/rewrites. Include unknown-route 404 and direct navigation tests.

Marketplace data integrations are not portable configuration. Retain a reachable third-party database initially if appropriate or use [data migration](data.md); Postgres maps to Schema To Go. Keep the source deployment available for rollback through DNS cutover.

Acceptance examples: a dynamic route responds under the persistent server, the scheduled command produces one digest per period with duplicate suppression, unauthorized cron requests fail, redirects/headers/images match the source behavior, and durable state survives a web process restart.
