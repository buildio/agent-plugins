#!/usr/bin/env python3
"""Verify public template routes without changing application data."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

DEFAULT_CHECKS = [('/',200),('/healthz',200),('/readyz',200),('/assets/build-skill-missing.js',404)]
MAX_BODY_BYTES = 2 * 1024 * 1024

def bounded_body(stream) -> bytes:
    body = stream.read(MAX_BODY_BYTES + 1)
    if len(body) > MAX_BODY_BYTES:
        raise RuntimeError('HTTP response exceeds the size limit.')
    return body

def fetch(url: str, timeout: int) -> tuple[int, bytes, str]:
    try:
        with urlopen(Request(url, headers={'Accept':'text/html,application/json;q=0.9,*/*;q=0.8'}), timeout=timeout) as response:
            return response.status, bounded_body(response), 'urllib'
    except HTTPError as error:
        return error.code, bounded_body(error), 'urllib'
    except URLError:
        # System curl may use the OS trust store; it must still verify TLS.
        curl = shutil.which('curl')
        if not curl:
            raise
        # Keep response bytes out of capture_output: a large streamed body
        # must not consume unbounded RAM before it can be checked.
        with tempfile.TemporaryDirectory(prefix='build-http-probe-') as temporary:
            output = Path(temporary) / 'response'
            p = subprocess.run([curl,'--disable','--silent','--show-error','--location','--max-time',str(timeout),
                                '--max-filesize',str(MAX_BODY_BYTES),
                                '--header','Accept: text/html,application/json;q=0.9,*/*;q=0.8',
                                '--output',str(output),'--write-out','%{http_code}',url],
                               capture_output=True, timeout=timeout+2)
            if p.returncode == 63 or (output.exists() and output.stat().st_size > MAX_BODY_BYTES):
                raise RuntimeError('HTTP response exceeds the size limit.')
            if p.returncode:
                raise RuntimeError(p.stderr.decode(errors='replace').strip())
            if not output.exists():
                return int(p.stdout.strip()), b'', 'curl'
            with output.open('rb') as stream:
                return int(p.stdout.strip()), bounded_body(stream), 'curl'

def verify(base: str, checks: list[tuple[str,int]], timeout: int, tasks: bool=False, template_health: bool=True) -> list[dict]:
    results = []
    for route, expected in checks + ([('/api/tasks',200)] if tasks else []):
        row = {'path':route,'expected_status':expected,'passed':False}
        try:
            status, body, client = fetch(base.rstrip('/')+route, timeout)
            row.update(status=status, client=client, passed=status==expected)
            if template_health and status==200 and route in ['/healthz','/readyz']:
                health = json.loads(body)
                correct = 'ok' if route=='/healthz' else 'ready'
                row['health_status'] = health.get('status') if isinstance(health,dict) else None
                healthy = row['health_status']==correct or (route=='/readyz' and row['health_status']=='ok' and health.get('mode')=='static')
                row['passed'] = row['passed'] and healthy
            if status==200 and route=='/api/tasks':
                data = json.loads(body)
                row['tasks_array'] = isinstance(data,dict) and isinstance(data.get('tasks'),list)
                row['passed'] = row['passed'] and row['tasks_array']
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            row['passed'] = False
            row['error'] = str(error)
        results.append(row)
    return results

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--tasks', action='store_true', help='Also verify the task listing; does not create records.')
    parser.add_argument('--check', action='append', help='Override default checks with /path=STATUS. Repeat for more routes.')
    parser.add_argument('--timeout', type=int, default=12)
    args = parser.parse_args()
    parsed = urlsplit(args.url)
    if parsed.scheme not in ['http','https'] or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
        parser.error('Pass a public app base URL without credentials, queries, or fragments.')
    if not 1 <= args.timeout <= 60:
        parser.error('--timeout must be between 1 and 60 seconds.')
    checks = DEFAULT_CHECKS
    if args.check:
        try:
            checks = [(s.rsplit('=',1)[0],int(s.rsplit('=',1)[1])) for s in args.check]
            if any(not route.startswith('/') or route.startswith('//') or not 100<=status<=599 for route,status in checks):
                raise ValueError()
        except (ValueError, IndexError):
            parser.error('Each --check must be /path=STATUS with a valid HTTP status.')
    results = verify(args.url, checks, args.timeout, args.tasks, template_health=not args.check)
    evidence = {'url':args.url, 'checked_at':datetime.now(timezone.utc).isoformat(),
                'read_only':True, 'passed':all(r['passed'] for r in results), 'checks':results,
                'browser_verification':'Not performed by this HTTP helper.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2)+'\n')
    print(json.dumps(evidence, indent=2))
    return 0 if evidence['passed'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
