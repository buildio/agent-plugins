"""Offline tests for deployment staging, HTTP checks, and evidence privacy."""
from pathlib import Path
import importlib.util
import contextlib
import io
import tarfile
import json
import os
import sys
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import bld
import prepare
import verify
spec = importlib.util.spec_from_file_location('build_inspect', SCRIPTS/'collect.py')
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)

class StagingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name).resolve() / 'catalog'
        self.repo.mkdir()
        apps = []
        for name in sorted(set(prepare.ALIASES.values())):
            source = self.repo / 'templates' / name
            source.mkdir(parents=True)
            (source / 'Dockerfile').write_text('FROM scratch\n')
            apps.append({'id':name, 'directory':'templates/' + name, 'runtime':'fixture',
                         'framework':'fixture', 'backend':None})
        (self.repo / 'examples.json').write_text(json.dumps({'examples':apps}))

    def test_all_aliases_select_catalog_apps(self):
        for alias, expected in prepare.ALIASES.items():
            self.assertEqual(prepare.resolve(self.repo, alias)['id'], expected)

    def test_stage_excludes_secrets_and_dependencies_but_keeps_docs(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)/'source';source.mkdir()
            (source/'Dockerfile').write_text('FROM scratch\n')
            (source/'.env').write_text('TOKEN=test-secret')
            (source/'.env.example').write_text('PORT=3000')
            (source/'node_modules').mkdir();(source/'node_modules'/'package.json').write_text('{}')
            (source/'.nuxt').mkdir();(source/'.nuxt'/'tsconfig.json').write_text('{}')
            (source/'docs').mkdir();(source/'docs'/'screenshot.png').write_bytes(b'fixture')
            (source/'tests').mkdir();(source/'tests'/'api.py').write_text('test source')
            for name in ['vendor/bundle', 'tmp', 'log', 'target']:
                (source/name).mkdir(parents=True);(source/name/'generated').write_text('generated build output')
            (source/'config').mkdir();(source/'config'/'application.rb').write_text('Rails application')
            (source/'Gemfile').write_text('gem rails')
            (source/'vendor'/'assets').mkdir();(source/'vendor'/'assets'/'keep.js').write_text('source asset')
            (source/'pom.xml').write_text('<project/>')
            (source/'Gemfile.lock').write_text('locked dependencies')
            target = Path(temp)/'copy';prepare.stage(source,target)
            self.assertFalse((target/'.env').exists())
            self.assertFalse((target/'node_modules').exists())
            self.assertFalse((target/'.nuxt').exists())
            self.assertTrue((target/'.env.example').is_file())
            self.assertTrue((target/'tests'/'api.py').is_file())
            self.assertEqual((target/'docs'/'screenshot.png').read_bytes(),b'fixture')
            for name in ['vendor/bundle', 'tmp', 'log', 'target']:
                self.assertFalse((target/name).exists())
            self.assertEqual((target/'vendor'/'assets'/'keep.js').read_text(), 'source asset')
            self.assertEqual((target/'pom.xml').read_text(), '<project/>')
            self.assertEqual((target/'Gemfile.lock').read_text(), 'locked dependencies')

    def test_kit_generated_output_is_scoped_to_framework_apps(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'source';source.mkdir()
            (source/'build').mkdir();(source/'build'/'source.txt').write_text('keep outside Kit')
            (source/'.svelte-kit').mkdir();(source/'.svelte-kit'/'generated.json').write_text('{}')
            custom=Path(temp)/'custom';prepare.stage(source,custom)
            self.assertEqual((custom/'build'/'source.txt').read_text(),'keep outside Kit')
            self.assertFalse((custom/'.svelte-kit').exists())
            (source/'package.json').write_text(json.dumps({'devDependencies':{'@sveltejs/kit':'3.2.0'}}))
            kit=Path(temp)/'kit';prepare.stage(source,kit)
            self.assertFalse((kit/'build').exists())
            self.assertTrue((kit/'package.json').is_file())

    def test_stage_excludes_runtime_state_and_known_credential_files(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'source';source.mkdir()
            for name in ['.data/outbox/invitation.json','.aws/credentials',
                         '.docker/config.json','.kube/config','.netrc','_netrc',
                         '.git-credentials','.pypirc']:
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text('fixture-private-state')
            target=Path(temp)/'stage';prepare.stage(source,target)
            self.assertFalse(any(path.is_file() for path in target.rglob('*')))

    def test_stage_preserves_safe_npm_config_and_public_ca(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'source';source.mkdir()
            config='registry=https://registry.example.invalid\n//registry.example.invalid/:_authToken=${NPM_TOKEN}\nengine-strict=true\n'
            (source/'.npmrc').write_text(config)
            (source/'public-ca.pem').write_text('fixture-public-certificate')
            target=Path(temp)/'stage';prepare.stage(source,target)
            self.assertEqual((target/'.npmrc').read_text(),config)
            self.assertEqual((target/'public-ca.pem').read_text(),'fixture-public-certificate')

    def test_stage_excludes_embedded_npm_credentials(self):
        for config in ['//registry.example.invalid/:_authToken=fixture-private',
                       '_auth=fixture-base64',
                       'registry=https://fixture:private@registry.example.invalid']:
            with self.subTest(config=config),tempfile.TemporaryDirectory() as temp:
                source=Path(temp)/'source';source.mkdir()
                (source/'.npmrc').write_text(config)
                target=Path(temp)/'stage';prepare.stage(source,target)
                self.assertFalse((target/'.npmrc').exists())

    def test_internal_links_cannot_restore_excluded_state(self):
        for filename in ['.env','.data/outbox.json','.npmrc']:
            with self.subTest(filename=filename),tempfile.TemporaryDirectory() as temp:
                source=Path(temp)/'source';source.mkdir()
                excluded=source/filename;excluded.parent.mkdir(parents=True,exist_ok=True)
                excluded.write_text('_authToken=fixture-private')
                (source/'ordinary-config').symlink_to(excluded)
                target=Path(temp)/'stage'
                with self.assertRaisesRegex(ValueError,'excluded deployment input'):
                    prepare.stage(source,target)
                self.assertFalse(target.exists())

    def test_stage_refuses_existing_or_nested_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'source';source.mkdir()
            with self.assertRaises(ValueError):prepare.stage(source,source)
            with self.assertRaises(ValueError):prepare.stage(source,source/'nested')
            existing=Path(temp)/'existing';existing.mkdir()
            with self.assertRaises(ValueError):prepare.stage(source,existing)

    def test_links_cannot_escape_but_internal_absolute_link_becomes_portable(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'source';source.mkdir();(source/'asset').write_text('asset')
            (source/'link').symlink_to(source/'asset')
            target=Path(temp)/'copy';prepare.stage(source,target)
            self.assertEqual((target/'link').read_text(),'asset')
            self.assertTrue((target/'link').resolve().is_relative_to(target.resolve()))
            outside=Path(temp)/'private';outside.write_text('private')
            (source/'external').symlink_to(outside)
            with self.assertRaises(ValueError):prepare.stage(source,Path(temp)/'unsafe')

    def test_unknown_template_does_not_guess_a_deployment(self):
        with self.assertRaises(ValueError):prepare.resolve(self.repo,'unknown-template-xyz')

    def test_saved_target_is_explicitly_historical(self):
        with tempfile.TemporaryDirectory() as temp:
            repo=Path(temp);(repo/'deployments').mkdir()
            (repo/'deployments'/'build-targets.json').write_text(json.dumps({'templates':{'react':{'app':'existing-app'}}}))
            target=prepare.existing_target(repo,'react')
            self.assertEqual(target['app'],'existing-app')
            self.assertTrue(target['requires_live_confirmation'])

    def test_reports_do_not_imply_a_deployment_target(self):
        with tempfile.TemporaryDirectory() as temp:
            repo=Path(temp);(repo/'deployments').mkdir()
            (repo/'deployments'/'results-react.json').write_text(json.dumps({
                'app_name':'unrelated-app',
                'cli':{'apps:info':{'team':{'name':'other-team'},'region':'other-region'}}
            }))
            self.assertIsNone(prepare.existing_target(repo,'react'))

    def test_explicit_and_environment_catalog_selection(self):
        with patch.dict(os.environ, {'BUILD_EXAMPLES_REPO':str(self.repo)}):
            self.assertEqual(prepare.find_repo(), self.repo)
            invalid = Path(self.temp.name) / 'not-a-catalog'
            with self.assertRaises(ValueError):
                prepare.find_repo(str(invalid), required=False)
        with patch.dict(os.environ, {'BUILD_EXAMPLES_REPO':str(invalid)}):
            with self.assertRaises(ValueError):
                prepare.find_repo(required=False)

    def test_catalog_checkout_is_optional_for_a_custom_app(self):
        source = Path(self.temp.name) / 'custom-app'
        source.mkdir()
        (source / 'Dockerfile').write_text('FROM scratch\n')
        app = prepare.resolve(None, str(source))
        self.assertEqual(app['source'], str(source.resolve()))
        self.assertEqual(app['runtime'], 'custom')
        self.assertEqual(app['id'], 'custom-app')
        with self.assertRaises(ValueError):
            prepare.resolve(None, None)
        with self.assertRaises(ValueError):
            prepare.resolve(None, 'react')

    def test_cli_stages_custom_app_from_outside_any_catalog(self):
        source = Path(self.temp.name) / 'react'
        source.mkdir()
        (source / 'Dockerfile').write_text('FROM scratch\n')
        (source / 'README.md').write_text('App instructions')
        (source / '.env').write_text('TOKEN=private')
        metadata = {'id':'task-17', 'owner':'team-2', 'created_at':'2026-10-01T12:34:56Z',
                    'details':{'labels':['fixture'], 'parent_id':'task-4'}}
        (source / 'fixture.json').write_text(json.dumps(metadata))
        script = source / 'start.sh'
        script.write_text('#!/bin/sh\nexit 0\n')
        script.chmod(0o755)
        os.utime(script, (1700000000, 1700000000))
        (source / 'current-fixture').symlink_to(source / 'fixture.json')
        destination = Path(self.temp.name) / 'staged'
        old_cwd = Path.cwd()
        output = io.StringIO()
        try:
            os.chdir(self.temp.name)
            with patch.dict(os.environ, {}, clear=True), patch.object(sys, 'argv',
                    ['prepare.py', str(source), '--stage', str(destination)]), contextlib.redirect_stdout(output):
                self.assertEqual(prepare.main(), 0)
        finally:
            os.chdir(old_cwd)
        result = json.loads(output.getvalue())
        self.assertIsNone(result['repo'])
        self.assertIsNone(result['target'])
        self.assertTrue(result['needs_target_creation'])
        self.assertFalse(result['mutates_cloud'])
        self.assertEqual(result['staged_at'], str(destination.resolve()))
        self.assertFalse((destination / '.env').exists())
        self.assertEqual(json.loads((destination / 'fixture.json').read_text()), metadata)
        self.assertEqual((destination / 'start.sh').stat().st_mode & 0o777, 0o755)
        self.assertEqual((destination / 'start.sh').stat().st_mtime_ns, script.stat().st_mtime_ns)
        self.assertEqual((destination / 'current-fixture').resolve(), destination.resolve() / 'fixture.json')
        self.assertEqual(json.loads((destination / 'current-fixture').read_text()), metadata)

    def test_custom_app_does_not_inherit_same_named_catalog_target(self):
        source = Path(self.temp.name) / 'react'
        source.mkdir()
        (source / 'Dockerfile').write_text('FROM scratch\n')
        (self.repo / 'deployments').mkdir()
        (self.repo / 'deployments' / 'build-targets.json').write_text(json.dumps(
            {'templates':{'react':{'app':'unrelated-template-app'}}}))
        output = io.StringIO()
        with patch.object(sys, 'argv', ['prepare.py', str(source), '--repo', str(self.repo)]), contextlib.redirect_stdout(output):
            self.assertEqual(prepare.main(), 0)
        self.assertIsNone(json.loads(output.getvalue())['target'])

    def test_catalog_relative_path_retains_catalog_metadata(self):
        original = prepare.catalog(self.repo)[0]
        resolved = prepare.resolve(self.repo, str(self.repo / original['directory']))
        for key, value in original.items():
            self.assertEqual(resolved[key], value)

    def test_cli_does_not_ignore_invalid_explicit_catalog(self):
        source = Path(self.temp.name) / 'app'
        source.mkdir()
        (source / 'Dockerfile').write_text('FROM scratch\n')
        stderr = io.StringIO()
        with patch.object(sys, 'argv', ['prepare.py', str(source), '--repo', str(source)]), contextlib.redirect_stderr(stderr):
            self.assertEqual(prepare.main(), 2)
        self.assertIn('Cannot find examples.json', stderr.getvalue())


class PrivacyTests(unittest.TestCase):
    def test_sensitive_fields_and_presigned_source_are_not_saved(self):
        dirty={'source_blob':{'url':'https://storage.example/source?signature=private','version':'sha'},'password':'private','config_vars':{'SERVICE_URL':'service://u:p@host/resource'},'user':{'email':'person@example.com'},'state':'succeeded'}
        clean=evidence.clean(dirty)
        self.assertEqual(clean,{'source_blob':{'version':'sha'},'state':'succeeded'})

    def test_logs_remove_service_credentials_signed_queries_and_tokens(self):
        dirty='service://user:pass@host/resource https://user:pass@host/source?X-Amz-Signature=abc TOKEN=private Authorization: Bearer abc123'
        clean=evidence.scrub(dirty)
        for secret in ['user:pass','Signature=abc','private','abc123']:
            self.assertNotIn(secret,clean)
        self.assertIn('https://host/source',clean)

    def test_logs_redact_json_and_http_authentication_headers(self):
        messages=[
            '{"headers":{"Authorization":"Bearer fixture-auth","Cookie":"session=fixture-cookie","Set-Cookie":"session=fixture-cookie; Secure"},"status":200}',
            "{'authorization': 'Basic fixture-auth', 'cookie': 'session=fixture-cookie'}",
            'Proxy-Authorization: Basic fixture-auth\nCookie: session=fixture-cookie; other=value\nSet-Cookie: session=fixture-cookie; HttpOnly',
        ]
        for message in messages:
            with self.subTest(message=message):
                cleaned=evidence.scrub(message)
                self.assertNotIn('fixture-auth',cleaned)
                self.assertNotIn('fixture-cookie',cleaned)
                self.assertIn('[redacted]',cleaned)
        self.assertIn('"status":200',evidence.scrub(messages[0]))
        record=json.loads(evidence.scrub(messages[0]))
        self.assertEqual(record['status'],200)
        self.assertEqual(record['headers']['Authorization'],'[redacted]')

    def test_collector_addon_evidence_is_readonly_and_sanitized(self):
        commands = []
        def run(command, **kwargs):
            commands.append(command)
            if '--version' in command:
                output = 'bld fixture'
            elif command[1] == 'addons':
                output = json.dumps([{'id':'addon-17', 'name':'fixture-db',
                                      'config_vars':{'DATABASE_URL':'postgres://private'},
                                      'service_url':'redis://user:password@db/internal'}])
            else:
                output = '[]' if '-j' in command else ''
            return SimpleNamespace(returncode=0, stdout=output, stderr='')
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(sys, 'argv', ['collect.py', '--app', 'fixture-app', '--output', temp, '--addons']), patch.object(bld, 'cli_command', return_value=['bld']), patch.object(evidence.subprocess, 'run', side_effect=run), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(evidence.main(), 0)
            saved = json.loads((Path(temp) / 'platform.json').read_text())
            addon = saved['cli']['addons']['data'][0]
            self.assertEqual(addon['id'], 'addon-17')
            self.assertEqual(addon['name'], 'fixture-db')
            self.assertNotIn('config_vars', addon)
            self.assertNotIn('user:password', json.dumps(saved))
            self.assertIn(['bld', 'addons', '-j', '-a', 'fixture-app'], commands)
            self.assertFalse(any('create' in ' '.join(command) for command in commands))


class CliBootstrapTests(unittest.TestCase):
    def test_archive_member_paths_cannot_escape_binary_destination(self):
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode='w:gz') as archive:
            link=tarfile.TarInfo('bld');link.type=tarfile.SYMTYPE;link.linkname='/private/file';archive.addfile(link)
            item=tarfile.TarInfo('../../nested/bld');payload=b'official-cli-fixture';item.size=len(payload);archive.addfile(item,io.BytesIO(payload))
        self.assertEqual(bld.extract_binary(stream.getvalue(),'release.tar.gz','bld'),b'official-cli-fixture')
    def test_wrong_digest_prevents_installation(self):
        with tempfile.TemporaryDirectory() as temp:
            release={'tag_name':'v9.9.9','assets':[{'name':'bld-linux-arm64.zip','browser_download_url':'https://github.com/buildio/cli/releases/download/v9.9.9/bld-linux-arm64.zip','digest':'sha256:'+'0'*64}]}
            with patch.object(bld,'fetch',return_value=b'invalid-content'):
                with self.assertRaises(bld.BootstrapError):bld.install_binary(release,'linux','arm64',Path(temp))
            self.assertFalse((Path(temp)/'v9.9.9').exists())
    def test_docker_login_does_not_mutate_readonly_credentials(self):
        with patch.object(bld,'select_runtime',return_value=(['docker-fixture'],{'runtime':'docker'})), patch.object(bld.subprocess,'run') as run, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(bld.main(['login']),1)
            run.assert_not_called()

    def test_docker_auth_guard_handles_global_options(self):
        for args in [['--no-ansi','logout'],['-n','login'],['--','oidc-login'],['login','--','--help']]:
            with self.subTest(args=args),patch.object(bld,'select_runtime',return_value=(['docker-fixture'],{'runtime':'docker'})),patch.object(bld.subprocess,'run') as run,contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(bld.main(args),1)
                run.assert_not_called()

    def test_docker_auth_help_and_similar_config_keys_remain_available(self):
        for args in [['--no-ansi','login','--help'],['config:get','login']]:
            with self.subTest(args=args),patch.object(bld,'select_runtime',return_value=(['docker-fixture'],{'runtime':'docker'})),patch.object(bld.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as run:
                self.assertEqual(bld.main(args),0)
                run.assert_called_once_with(['docker-fixture',*args])
    def test_docker_preserves_stdin_and_mounts_login_readonly(self):
        with tempfile.TemporaryDirectory() as temp:
            home=Path(temp)/'home';home.mkdir();(home/'.netrc').write_text('fixture')
            with patch.object(bld.Path,'home',return_value=home),patch.object(bld.shutil,'which',return_value='/usr/bin/docker'):
                command=bld.docker_command(Path(temp)/'bld',Path(temp))
            self.assertIn('-i',command)
            self.assertIn(f'type=bind,source={home}/.netrc,target=/root/.netrc,readonly',command)
            self.assertNotIn('fixture',command)

class Handler(BaseHTTPRequestHandler):
    mode='static'
    received=[]
    private_header_received=False
    def do_GET(self):
        self.__class__.received.append((self.path,self.headers.get('Accept','')))
        if self.headers.get('X-Injected-By-CurlConfig'):
            self.__class__.private_header_received=True
        if self.path=='/':status,body=200,b'<h1>App</h1>'
        elif self.path=='/healthz':status,body=200,b'{"status":"ok"}'
        elif self.path=='/readyz':
            if self.mode=='html-health':status,body=200,b'<html>maintenance</html>'
            else:status,body=(200,b'{"status":"ok","mode":"static"}') if self.mode=='static' else (503,b'{"status":"unavailable"}')
        elif self.path=='/api/tasks':status,body=(200,b'not json') if self.mode=='bad-tasks' else (200,b'{"tasks":[]}')
        elif self.path=='/custom-health':status,body=200,b'healthy'
        elif self.path=='/oversized':status,body=200,b'x'*128
        elif self.path=='/empty':status,body=204,b''
        else:status,body=404,b'not found'
        self.send_response(status);self.end_headers();self.wfile.write(body)
    def log_message(self,*args):pass

class VerificationTests(unittest.TestCase):
    def setUp(self):
        Handler.mode='static';Handler.received=[];Handler.private_header_received=False
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
    def test_static_readiness_and_missing_asset_contract(self):
        results=verify.verify(self.url,verify.DEFAULT_CHECKS,2)
        self.assertTrue(all(r['passed'] for r in results))
        self.assertTrue(all('text/html' in accept for path,accept in Handler.received))
    def test_readiness_failure_does_not_pass(self):
        Handler.mode='unavailable'
        results=verify.verify(self.url,verify.DEFAULT_CHECKS,2,tasks=True)
        self.assertFalse(all(r['passed'] for r in results))
        self.assertTrue(next(r for r in results if r['path']=='/api/tasks')['passed'])
    def test_html_maintenance_page_is_not_healthy_json(self):
        Handler.mode='html-health'
        results=verify.verify(self.url,[('/readyz',200)],2)
        self.assertFalse(results[0]['passed'])
        self.assertIn('error',results[0])
    def test_malformed_task_json_does_not_pass_on_http_200(self):
        Handler.mode='bad-tasks'
        results=verify.verify(self.url,[],2,tasks=True)
        self.assertFalse(results[0]['passed'])
        self.assertIn('error',results[0])
    def test_custom_contract_can_check_plain_text_health(self):
        results=verify.verify(self.url,[('/custom-health',200)],2,template_health=False)
        self.assertTrue(results[0]['passed'])

    def test_urllib_rejects_oversized_response(self):
        with patch.object(verify,'MAX_BODY_BYTES',64):
            with self.assertRaisesRegex(RuntimeError,'size limit'):
                verify.fetch(self.url+'/oversized',2)

    @unittest.skipUnless(verify.shutil.which('curl'),'curl is not installed')
    def test_curl_fallback_preserves_status_and_cleans_temporary_bodies(self):
        original=tempfile.TemporaryDirectory
        created=[]
        with original() as parent:
            def temporary(*args,**kwargs):
                directory=original(*args,dir=parent,**kwargs)
                created.append(Path(directory.name))
                return directory
            with patch.object(verify,'urlopen',side_effect=URLError('forced fixture fallback')),patch.object(verify.tempfile,'TemporaryDirectory',side_effect=temporary):
                for path,status in [('/',200),('/missing',404),('/empty',204)]:
                    actual,body,client=verify.fetch(self.url+path,2)
                    self.assertEqual(actual,status)
                    self.assertEqual(bool(body),status!=204)
                    self.assertEqual(client,'curl')
            self.assertEqual(len(created),3)
            self.assertTrue(all(not path.exists() for path in created))

    @unittest.skipUnless(verify.shutil.which('curl'),'curl is not installed')
    def test_curl_fallback_rejects_streamed_oversized_response(self):
        with patch.object(verify,'urlopen',side_effect=URLError('forced fixture fallback')),patch.object(verify,'MAX_BODY_BYTES',64):
            with self.assertRaisesRegex(RuntimeError,'size limit'):
                verify.fetch(self.url+'/oversized',2)

    @unittest.skipUnless(verify.shutil.which('curl'),'curl is not installed')
    def test_curl_fallback_ignores_user_configuration(self):
        with tempfile.TemporaryDirectory() as home:
            (Path(home)/'.curlrc').write_text('header = "X-Injected-By-CurlConfig: fixture-private"\n')
            with patch.dict(os.environ,{'CURL_HOME':home}),patch.object(verify,'urlopen',side_effect=URLError('forced fixture fallback')):
                status,body,client=verify.fetch(self.url,2)
            self.assertEqual(status,200)
            self.assertEqual(client,'curl')
            self.assertFalse(Handler.private_header_received)

if __name__=='__main__':unittest.main()
