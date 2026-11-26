# Build.io plugin

Use Build.io from Claude Code or Codex. The plugin has skills to deploy and migrate apps. It also connects to the Build MCP server at `https://app.adamantium.io/api/mcp`.

## Contents

- [Install the plugin](#install-the-plugin)
- [Skills](#skills)
- [Contributing and local setup](CONTRIBUTING.md)
- [License](LICENSE)

## Install the plugin

Install the plugin and start a session. The client opens the browser for OAuth sign-in on first use. Grant the `mcp:write` scope to allow changes. Without it, only reads work.

### Install in Claude Code

Run these commands from any folder. The branch is `feat/setup-agent-plugin-stg`. Remove `#feat/setup-agent-plugin-stg` after it is merged to `main`.

```sh
claude plugin marketplace add buildio/skills#feat/setup-agent-plugin-stg
claude plugin install build@build
```

Then start a new Claude Code session. Type `/skills` to check that `build-deploy` and `build-migrate` are listed. Type `/mcp` to sign in to the MCP server.

To remove the plugin:

```sh
claude plugin uninstall build@build
claude plugin marketplace remove build
```

### Install in Codex

Run these commands from any folder. Remove `--ref feat/setup-agent-plugin-stg` after it is merged to `main`.

```sh
codex plugin marketplace add buildio/skills --ref feat/setup-agent-plugin-stg
codex plugin add build@build
```

Then start a new Codex session. Ask "Which Build.io skills do you have?" to test it.

To remove the plugin:

```sh
codex plugin remove build@build
codex plugin marketplace remove build
```

### Install with npx

This installs the plugin in every supported tool that you have. It reads only the default branch, so use it after the merge to `main`:

```sh
npx plugins add buildio/skills
```

To use the feature branch before the merge, clone it first:

```sh
git clone --branch feat/setup-agent-plugin-stg https://github.com/buildio/skills.git /tmp/build-skills
npx plugins add /tmp/build-skills
```

Use `--target` to pick one tool only. To see what it finds without an install, run `npx plugins discover /tmp/build-skills`.

### Test from a local copy

Run these in the folder of this repo:

```sh
claude --plugin-dir .
codex plugin marketplace add .
npx plugins add .
```

## Skills

Deploy and migrate apps on Build.io with [Agent Skills](https://agentskills.io/specification).

| Skill | Purpose |
| --- | --- |
| [build-deploy](skills/build-deploy/SKILL.md) | Deploy native buildpack apps, Dockerfile apps, and catalog templates. |
| [build-migrate](skills/build-migrate/SKILL.md) | Migrate from Heroku, Render, Vercel, or AWS. |

### Install the skills only

Install for all six agents in the current project (requires Node.js):

```sh
npx skills add buildio/skills --skill build-deploy build-migrate --agent codex claude-code opencode github-copilot grok gemini-cli
```

Or install for all projects:

```sh
npx skills add buildio/skills --skill build-deploy build-migrate --agent codex claude-code opencode github-copilot grok gemini-cli --global
```

### Use the skills

Deployments need Git, network access, and a Build login. Helpers use Python 3.10+; the skills can install the Build CLI. Use these examples inside your agent:

#### Codex

```text
$build-deploy /path/to/app
```

```text
$build-migrate heroku /path/to/app plan
```

#### Claude Code and [Grok Build](https://docs.x.ai/build/features/skills-plugins-marketplaces)

```text
/build-deploy /path/to/app
```

```text
/build-migrate heroku /path/to/app plan
```

#### [OpenCode](https://opencode.ai/docs/skills/)

```text
@build-deploy Deploy /path/to/app to Build.io.
```

```text
@build-migrate Plan a Heroku migration for /path/to/app.
```

#### [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)

```text
Use /build-deploy to deploy /path/to/app to Build.io.
```

```text
Use /build-migrate to plan a Heroku migration for /path/to/app.
```

#### [Gemini CLI](https://geminicli.com/docs/cli/skills/)

```text
Use build-deploy to deploy /path/to/app to Build.io.
```

```text
Use build-migrate to plan a Heroku migration for /path/to/app.
```
