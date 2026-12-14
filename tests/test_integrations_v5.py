"""Boundary tests for portable composition and opt-in read-only integrations."""
import http.client
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
from context import compose, available_modules
from local_server import make_server, compose_request
from mcp_server import Session
import slopward_api


class CompositionTests(unittest.TestCase):
    def test_default_bytes_and_manifest(self):
        self.assertEqual(compose()['text'], (ROOT / 'SLOPWARD.txt').read_text(encoding='utf-8'))
        self.assertEqual(compose()['characters'], len(compose()['text']))
        self.assertEqual(len(compose()['sha256']), 64)

    def test_modules_do_not_repeat_default_lenses(self):
        r = compose(['writing', 'research'])
        self.assertTrue(r['compact'])
        self.assertEqual([x['path'] for x in r['components']], ['core/protocol.md', 'modules/writing.md', 'modules/research.md'])
        self.assertIn((ROOT / 'modules/writing.md').read_text(encoding='utf-8').strip(), r['text'])

    def test_unknown_escaped_duplicate_modules_fail(self):
        for args in (['../../LICENSE'], ['writing', 'writing'], ['WRITING'], [''], [None]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                compose(args)

    def test_budget_cannot_silently_drop_rules(self):
        with self.assertRaisesRegex(ValueError, 'complete prompt needs'):
            compose(['code', 'research'], max_chars=100)
        for n in (True, -1, 100001, 100.5):
            with self.subTest(n=n), self.assertRaises(ValueError):
                compose(max_chars=n)

    def test_remote_request_cannot_select_files_or_execute(self):
        for request in ({'path': '../LICENSE'}, {'command': 'whoami'}, {'task': 'read my files'}, [], None):
            with self.subTest(request=request), self.assertRaises(ValueError):
                compose_request(request)

    def test_sdk_checks_actual_files_without_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / 'a.json').write_text('{"a":1,"a":2}')
            (p / 'slopward.project.json').write_text(json.dumps({'schema':1, 'profile':'universal', 'artifacts':['a.json']}))
            r = slopward_api.check_project(p)
            self.assertEqual(r['status'], 'BLOCKED')
            self.assertFalse((p / '.slopward').exists())


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.token = 'test-only-not-a-real-secret-1234567'
        self.server = make_server(0, self.token)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(5)

    def request(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        h = {'Authorization': 'Bearer ' + self.token}
        h.update(headers or {})
        if body is not None and not isinstance(body, str):
            body = json.dumps(body)
            h.setdefault('Content-Type', 'application/json')
        try:
            c.request(method, path, body=body, headers=h)
            r = c.getresponse()
            return r.status, json.loads(r.read())
        finally:
            c.close()

    def test_real_http_compose_and_modules(self):
        status, body = self.request('POST', '/v1/compose', {'modules':['code']})
        self.assertEqual(status, 200)
        self.assertEqual(body['status'], 'INSTRUCTIONS_COMPOSED')
        self.assertEqual(body['modules'], ['code'])
        self.assertEqual(self.request('GET', '/v1/modules')[1]['modules'], available_modules())

    def test_auth_origin_host_and_path_boundaries(self):
        for headers, expected in [({'Authorization':'Bearer wrong'},401), ({'Origin':'https://example.invalid'},403), ({'Host':'example.invalid'},403)]:
            with self.subTest(headers=headers):
                self.assertEqual(self.request('GET', '/v1/prompt', headers=headers)[0], expected)
        self.assertEqual(self.request('GET', '/../../LICENSE')[0], 404)

    def test_invalid_bodies_and_unknown_fields_fail(self):
        self.assertEqual(self.request('POST', '/v1/compose', {'file':'README.md'})[0], 400)
        self.assertEqual(self.request('POST', '/v1/compose', '{', {'Content-Type':'application/json'})[0], 400)
        self.assertEqual(self.request('POST', '/v1/compose', 'x'*20000, {'Content-Type':'application/json'})[0], 413)


class MCPTests(unittest.TestCase):
    def ready(self):
        s = Session()
        r = s.handle({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'test','version':'1'}}})
        self.assertEqual(r['result']['protocolVersion'], '2025-06-18')
        self.assertIsNone(s.handle({'jsonrpc':'2.0','method':'notifications/initialized'}))
        return s

    def test_lifecycle_and_readonly_tool_discovery(self):
        s = Session()
        self.assertIn('error', s.handle({'jsonrpc':'2.0','id':0,'method':'tools/list'}))
        s = self.ready()
        tools = s.handle({'jsonrpc':'2.0','id':2,'method':'tools/list'})['result']['tools']
        self.assertEqual({t['name'] for t in tools}, {'slopward_modules','slopward_compose'})
        self.assertTrue(all(t['annotations']['readOnlyHint'] for t in tools))

    def test_rejects_unknown_tools_and_bad_arguments(self):
        s = self.ready()
        for name, args in [('shell',{}),('slopward_compose',{'file':'LICENSE'}),('slopward_modules',{'extra':1})]:
            r = s.handle({'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':name,'arguments':args}})
            self.assertIn('error', r)

    def test_real_stdio_has_json_only_and_recovers_parse_error(self):
        inputs = [
            '{',
            json.dumps({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'test','version':'1'}}}),
            json.dumps({'jsonrpc':'2.0','method':'notifications/initialized'}),
            json.dumps({'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'slopward_compose','arguments':{'modules':['research']}}})
        ]
        r = subprocess.run([sys.executable, str(ROOT/'slopward.py'), 'mcp'], input='\n'.join(inputs)+'\n', capture_output=True, text=True, encoding='utf-8', timeout=10, check=True)
        rows = [json.loads(x) for x in r.stdout.splitlines()]
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]['error']['code'], -32700)
        self.assertEqual(rows[-1]['result']['structuredContent']['modules'], ['research'])


if __name__ == '__main__':
    unittest.main()
