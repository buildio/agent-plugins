#!/usr/bin/env python3
"""Resolve templates and prepare clean deployment copies. No network or cloud writes."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit

ALIASES = {'reactjs':'react','next':'nextjs','next.js':'nextjs','tanstack-start':'tanstack','solid':'solidjs','solid.js':'solidjs','vuejs':'vue','vue.js':'vue','nuxtjs':'nuxt','nuxt.js':'nuxt','sveltejs':'svelte','svelte.js':'svelte','svelte-kit':'sveltekit','sinatra':'ruby','flask':'python','golang':'go','spring':'java','spring-boot':'java','springboot':'java','ruby-on-rails':'rails','nodejs':'node','node.js':'node','static':'nginx','static-site':'nginx','postgres':'node-postgres','postgresql':'node-postgres','pg':'node-postgres','mysql':'node-mysql','mariadb':'node-mysql'}
GENERATED = {'.git','node_modules','dist','out','.next','.nuxt','.svelte-kit','.output','.tanstack','coverage','test-results','playwright-report','.venv','venv','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','.bundle','.data','.cache','.vercel','.aws','.azure','.gcloud','.terraform'}
CREDENTIAL_FILES = {'.netrc','_netrc','.git-credentials','.pypirc','id_rsa','id_ed25519','id_ecdsa','id_dsa'}
CREDENTIAL_PATHS = {('.docker','config.json'),('.kube','config')}

def find_repo(explicit: str | None = None, *, required: bool = True) -> Path | None:
    configured = explicit or os.environ.get('BUILD_EXAMPLES_REPO')
    if configured:
        candidates = [Path(configured).expanduser().resolve()]
    else:
        cwd = Path.cwd().resolve()
        candidates = [cwd, *cwd.parents]
    for path in candidates:
        if (path / 'examples.json').is_file() and (path / 'templates').is_dir():
            return path
    if configured or required:
        raise ValueError('Cannot find examples.json and templates/. Pass --repo or set BUILD_EXAMPLES_REPO for catalog templates, or select a Dockerfile app directory.')
    return None

def catalog(repo: Path) -> list[dict]:
    data = json.loads((repo / 'examples.json').read_text())
    apps = data.get('examples', [])
    if not apps or len({a['id'] for a in apps}) != len(apps):
        raise ValueError('Template catalog is empty or has duplicate IDs.')
    for app in apps:
        source = (repo / app['directory']).resolve()
        if not source.is_relative_to((repo / 'templates').resolve()):
            raise ValueError('Catalog directory escapes templates/: ' + app['id'])
    return apps

def ignored(name: str) -> bool:
    return (name == '.DS_Store' or name in GENERATED or
            (name.startswith('.env') and name != '.env.example') or
            name.endswith(('.pyc', '.pyo', '.tsbuildinfo', '.log')) or
            name in CREDENTIAL_FILES)

def npmrc_has_credentials(path: Path) -> bool:
    """Retain project configuration and env references, not embedded auth values."""
    def environment_reference(value: str) -> bool:
        return re.fullmatch(r'\$\{[A-Za-z_][A-Za-z0-9_]*\}', value) is not None
    for line in path.read_text(errors='replace').splitlines():
        line = line.strip()
        if not line or line.startswith(('#',';')) or '=' not in line:
            continue
        key, value = line.split('=', 1)
        value = value.strip().strip('"\'')
        if not value:
            continue
        if re.search(r'(?:^|:)(?:_?authToken|_auth|_password|password|token)$', key.strip(), re.I):
            if not environment_reference(value):
                return True
        if '://' in value:
            try:
                parsed = urlsplit(value)
                if parsed.password and not environment_reference(parsed.password):
                    return True
                if parsed.username and parsed.password is None and not environment_reference(parsed.username):
                    return True
            except ValueError:
                pass
    return False

def existing_target(repo: Path, template: str) -> dict | None:
    registry = repo / 'deployments' / 'build-targets.json'
    if registry.is_file():
        data = json.loads(registry.read_text())
        item = data.get('templates', {}).get(template)
        if item:
            return {**item, 'record':str(registry), 'requires_live_confirmation':True}
    return None

def resolve(repo: Path | None, selection: str | None) -> dict:
    apps = catalog(repo) if repo is not None else []
    if selection is None:
        if repo is None:
            raise ValueError('Select a Dockerfile app directory, or pass --repo for catalog templates.')
        current = Path.cwd().resolve()
        matches = [a for a in apps if current.is_relative_to((repo / a['directory']).resolve())]
        if len(matches) != 1:
            raise ValueError('Choose a template: ' + ', '.join(a['id'] for a in apps))
        chosen = matches[0]
    else:
        name = ALIASES.get(selection.lower(), selection.lower())
        chosen = next((a for a in apps if a['id'] == name), None)
        if chosen is None:
            path = Path(selection).expanduser().resolve()
            if not path.is_dir() or not (path / 'Dockerfile').is_file():
                raise ValueError('Unknown template or Dockerfile app: ' + selection + ('. Options: ' + ', '.join(a['id'] for a in apps) if apps else '. Select a Dockerfile app directory or pass --repo for catalog templates.'))
            chosen = next((a for a in apps if (repo / a['directory']).resolve() == path), None)
            if chosen is None:
                chosen = {'id':re.sub('[^a-z0-9-]', '-', path.name.lower()).strip('-') or 'app', 'directory':str(path), 'runtime':'custom', 'framework':'custom', 'backend':None}
    source = (repo / chosen['directory']).resolve() if repo is not None else Path(chosen['directory']).resolve()
    if not (source / 'Dockerfile').is_file():
        raise ValueError('Missing app-local Dockerfile: ' + str(source))
    return {**chosen, 'source':str(source), 'readme':str(source / 'README.md')}

def stage(source: Path, destination: Path) -> None:
    source = source.expanduser().resolve()
    destination = destination.expanduser().resolve()
    if destination.exists():
        raise ValueError('Refusing to overwrite an existing staging directory: ' + str(destination))
    if destination.is_relative_to(source) or source.is_relative_to(destination):
        raise ValueError('Source and staging directories must not contain one another.')
    # Framework output is scoped to the app root; vendor assets and same-named
    # source directories in arbitrary Dockerfile apps must survive staging.
    generated_roots = set()
    package_file = source / 'package.json'
    if package_file.is_file():
        try:
            package = json.loads(package_file.read_text())
        except json.JSONDecodeError:
            package = {}
        if any('@sveltejs/kit' in (package.get(key) or {}) for key in ['dependencies', 'devDependencies']):
            generated_roots.add('build')
    if (source / 'pom.xml').is_file():
        generated_roots.add('target')
    rails = (source / 'config' / 'application.rb').is_file() and (source / 'Gemfile').is_file()
    if rails:
        generated_roots.update({'tmp', 'log'})
    credential_paths = set()
    def skip(directory: Path, name: str) -> bool:
        relative = (directory / name).relative_to(source)
        return (ignored(name) or
                relative in credential_paths or
                relative.parts[-2:] in CREDENTIAL_PATHS or
                (len(relative.parts) == 1 and name in generated_roots) or
                (rails and relative.parts == ('vendor', 'bundle')))
    links = []
    # Reject external links before copying: deployment source must be self-contained.
    for current, dirs, files in os.walk(source, followlinks=False):
        dirs[:] = [name for name in dirs if not skip(Path(current), name)]
        for name in [*dirs, *files]:
            if skip(Path(current), name):
                continue
            path = Path(current) / name
            if path.is_symlink():
                target = path.resolve()
                if not target.is_relative_to(source):
                    raise ValueError('Template contains an external symlink: ' + str(path.relative_to(source)))
                links.append((path.relative_to(source), target.relative_to(source), target.is_dir()))
            if name == '.npmrc' and path.is_file() and npmrc_has_credentials(path):
                credential_paths.update({path.relative_to(source), path.resolve().relative_to(source)})
    # A harmless-looking alias must not restore excluded secrets or produce a
    # dangling link to generated state that will not be copied.
    retained_links = []
    for relative, target, is_directory in links:
        if skip(source / relative.parent, relative.name):
            continue
        for index in range(1, len(target.parts) + 1):
            part = Path(*target.parts[:index])
            if skip(source / part.parent, part.name):
                raise ValueError('App symlink refers to an excluded deployment input: ' + str(relative))
        retained_links.append((relative, target, is_directory))
    shutil.copytree(source, destination, symlinks=True, ignore=lambda directory, names:[name for name in names if skip(Path(directory), name)])
    for relative, target, is_directory in retained_links:
        copied = destination / relative
        copied.unlink()
        copied.symlink_to(os.path.relpath(destination / target, copied.parent), target_is_directory=is_directory)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', nargs='?')
    parser.add_argument('--repo')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--stage', type=Path, help='Create a new clean app copy at this path; never overwrite.')
    parser.add_argument('--app', help='Explicit Build app target; live ownership must still be checked.')
    args = parser.parse_args()
    try:
        repo = find_repo(args.repo, required=args.list)
        if args.list:
            print(json.dumps({'repo':str(repo), 'templates':catalog(repo)}, indent=2))
            return 0
        app = resolve(repo, args.template)
        # Custom paths have no implied association with historical template apps.
        target = existing_target(repo, app['id']) if repo is not None and app['runtime'] != 'custom' else None
        if args.app:
            target = {'app':args.app, 'requires_live_confirmation':True}
        result = {'repo':str(repo) if repo is not None else None, 'template':app, 'target':target,
                  'needs_target_creation':target is None, 'mutates_cloud':False}
        if args.stage:
            stage(Path(app['source']), args.stage)
            result['staged_at'] = str(args.stage.expanduser().resolve())
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as error:
        print(str(error), file=sys.stderr)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
