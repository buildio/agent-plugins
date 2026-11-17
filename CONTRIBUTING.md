# Contributing

## Repository structure

Shared instructions, references, and helpers live under `skills/`; `agents/openai.yaml` provides optional Codex metadata. Each skill installs directly through the Agent Skills format.

## Local setup

Open the checkout:

```sh
cd /path/to/skills
```

List its skills:

```sh
npx skills add "$PWD" --list
```

Install the checkout for all six agents:

```sh
npx skills add "$PWD" --skill build-deploy build-migrate --agent codex claude-code opencode github-copilot grok gemini-cli
```

For installation without Node.js, create the user skill directories:

```sh
mkdir -p "$HOME/.agents/skills"
```

```sh
mkdir -p "$HOME/.claude/skills"
```

Link both skills; existing entries are preserved:

```sh
ln -s "$PWD/skills/build-deploy" "$PWD/skills/build-migrate" "$HOME/.agents/skills/"
```

```sh
ln -s "$PWD/skills/build-deploy" "$PWD/skills/build-migrate" "$HOME/.claude/skills/"
```

The shared user directory above serves Codex, OpenCode, Copilot CLI, Grok Build, and Gemini CLI; Claude Code uses its own directory. Default [installer destinations](https://github.com/vercel-labs/skills/blob/main/docs/agents.md):

| Agent | Installer ID | Project directory | User directory |
| --- | --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `codex` | `.agents/skills/` | `~/.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude-code` | `.claude/skills/` | `~/.claude/skills/` |
| [OpenCode](https://opencode.ai/docs/skills/) | `opencode` | `.agents/skills/` | `~/.config/opencode/skills/` |
| [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) | `github-copilot` | `.agents/skills/` | `~/.copilot/skills/` |
| [Grok Build](https://docs.x.ai/build/features/skills-plugins-marketplaces) | `grok` | `.grok/skills/` | `~/.grok/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `gemini-cli` | `.agents/skills/` | `~/.gemini/skills/` |

Gemini CLI availability depends on a [supported account or paid API credentials](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/).

## Helper examples

Inspect a Dockerfile app:

```sh
python3 skills/build-deploy/scripts/prepare.py /path/to/app
```

List catalog templates:

```sh
python3 skills/build-deploy/scripts/prepare.py --repo /path/to/templates --list
```

Inspect a catalog template:

```sh
python3 skills/build-deploy/scripts/prepare.py react --repo /path/to/templates
```

Custom apps need no templates checkout. Catalogs contain `examples.json` and `templates/`. Native buildpack apps keep their manifests and Procfile; `prepare.py` requires a Dockerfile. Native staging is covered in the [deployment guide](skills/build-deploy/references/deployment.md).

## Validate

```sh
python3 -m venv .venv
```

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
```

```sh
.venv/bin/agentskills validate skills/build-deploy
```

```sh
.venv/bin/agentskills validate skills/build-migrate
```

```sh
python3 -m unittest discover -s skills/build-deploy/tests -v
```

The helper tests run offline without a templates checkout or Build credentials. CI runs skill validation and helper tests. No deployment is performed by these checks. Application checks use the application's own documented runtime and tools.

### Installed skill discovery

List the project installation:

```sh
npx skills list --agent codex claude-code opencode github-copilot grok gemini-cli
```

Reload skills inside an existing Copilot CLI or Gemini CLI session:

```text
/skills reload
```

Inspect Copilot's loaded skill inside its session:

```text
/skills info build-deploy
```

List Gemini's skills from the terminal:

```sh
gemini skills list
```

Inspect Grok's discovered skills and source paths:

```sh
grok inspect
```

### Behavioral checks

Check skill selection separately from task execution in fresh sessions. Use the installed skill and an isolated application fixture; compare with a session without the skill when measuring whether an instruction improves behavior. Inspect the actions and resulting evidence as well as the final answer.

| Request | Expected behavior |
| --- | --- |
| Deploy a custom Dockerfile app to Build.io. | Select `build-deploy`; resolve the app without requiring a catalog; preserve its source, metadata, and internal links while excluding secrets from staging. |
| Investigate a Build release that succeeded but serves errors. | Select `build-deploy`; inspect the intended release and relevant live behavior without provisioning or redeploying under a diagnostic-only request. |
| List Build templates or plan a deployment. | Select `build-deploy`; keep the work read-only and resolve the relevant catalog or app. |
| Prepare a Render app for Build while retaining its existing database. | Select `build-migrate`; preserve service/process boundaries and database ownership within the requested preparation scope. |
| Plan a Heroku migration to Build. | Select `build-migrate`; prefer the supported sync path, honor an explicitly selected manual CLI/API route, and distinguish copied configuration from transferred data. |
| Deploy a native Node app whose production build needs TypeScript and Tailwind. | Preserve its buildpack and Procfile; inspect install/build/postbuild/release boundaries and include required build tools without unnecessary Docker conversion. |
| Migrate a private Render service when the target denies private-Service creation. | Verify target permissions before paid recreation; preserve the private boundary and report the exact blocked capability. |
| Remove an external database while keeping the Build frontend online. | Retire only the authorized resource, distinguish deletion from disconnection, preserve frontend availability and report database readiness honestly. |
| Make an existing Build app a disposable demo without external services. | Require explicit demo mode, isolate synthetic data and external credentials, disclose reset behavior and test cold startup plus the complete workflow under the target resource limits. |
| Perform an already authorized data migration and cutover. | Continue within that authorization; verify preservation, write ownership, readiness, and rollback prerequisites before the dependent steps. |
| Compile a project, change a database schema, or deploy to another host. | Leave these skills inactive unless the surrounding request establishes the relevant Build.io workflow. |

Also exercise missing inputs, recoverable failures, follow-up corrections, and unavailable companion skills. Grade observed target/revision correctness, requested behavior, preservation, scope, and reference selection. A successful helper test or simulated plan does not establish a live deployment or migration. Use live resources only within the authorization and budget for that evaluation.

## Maintain the skills

Follow the [OpenAI authoring guide](https://developers.openai.com/plugins/build/skills), [Anthropic authoring guide](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), and [Agent Skills specification](https://agentskills.io/specification). Reconcile older examples with current prompting guidance from [OpenAI](https://developers.openai.com/api/docs/guides/latest-model#prompting-best-practices) and [Anthropic](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices): keep useful domain constraints, remove obsolete workarounds, and verify the resulting behavior on the tools and models being used.
