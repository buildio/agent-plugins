# Build skills

Deploy and migrate apps on Build.io with [Agent Skills](https://agentskills.io/specification).

| Skill | Purpose |
| --- | --- |
| [build-deploy](skills/build-deploy/SKILL.md) | Deploy native buildpack apps, Dockerfile apps, and catalog templates. |
| [build-migrate](skills/build-migrate/SKILL.md) | Migrate from Heroku, Render, Vercel, or AWS. |

## Contents

- [Install](#install)
- [Use](#use)
  - [Codex](#codex)
  - [Claude Code and Grok Build](#claude-code-and-grok-build)
  - [OpenCode](#opencode)
  - [GitHub Copilot CLI](#github-copilot-cli)
  - [Gemini CLI](#gemini-cli)
- [Contributing and local setup](CONTRIBUTING.md)
- [License](LICENSE)

## Install

Install for all six agents in the current project (requires Node.js):

```sh
npx skills add buildio/skills --skill build-deploy build-migrate --agent codex claude-code opencode github-copilot grok gemini-cli
```

Or install for all projects:

```sh
npx skills add buildio/skills --skill build-deploy build-migrate --agent codex claude-code opencode github-copilot grok gemini-cli --global
```

## Use

Deployments need Git, network access, and a Build login. Helpers use Python 3.10+; the skills can install the Build CLI. Use these examples inside your agent:

### Codex

```text
$build-deploy /path/to/app
```

```text
$build-migrate heroku /path/to/app plan
```

### Claude Code and [Grok Build](https://docs.x.ai/build/features/skills-plugins-marketplaces)

```text
/build-deploy /path/to/app
```

```text
/build-migrate heroku /path/to/app plan
```

### [OpenCode](https://opencode.ai/docs/skills/)

```text
@build-deploy Deploy /path/to/app to Build.io.
```

```text
@build-migrate Plan a Heroku migration for /path/to/app.
```

### [GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)

```text
Use /build-deploy to deploy /path/to/app to Build.io.
```

```text
Use /build-migrate to plan a Heroku migration for /path/to/app.
```

### [Gemini CLI](https://geminicli.com/docs/cli/skills/)

```text
Use build-deploy to deploy /path/to/app to Build.io.
```

```text
Use build-migrate to plan a Heroku migration for /path/to/app.
```
