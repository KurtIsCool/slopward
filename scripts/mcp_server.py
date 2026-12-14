"""Minimal read-only MCP stdio server for Slopward instructions.

Targets MCP 2025-06-18. No filesystem tool, shell, sampling, HTTP transport,
model API, roots, credentials, third-party code or persistent state is exposed.
"""
import json
import sys
from pathlib import Path
from context import compose, available_modules
from local_server import compose_request

VERSION = '2025-06-18'
PACKAGE_VERSION = (Path(__file__).resolve().parents[1] / 'VERSION').read_text(encoding='utf-8').strip()
LIMIT = 65536


def error(identity, code, message):
    return {'jsonrpc': '2.0', 'id': identity, 'error': {'code': code, 'message': message}}


class Session:
    def __init__(self):
        self.initialized = False
        self.ready = False

    def handle(self, request):
        if not isinstance(request, dict) or request.get('jsonrpc') != '2.0':
            return error(None, -32600, 'Invalid Request')
        identity = request.get('id')
        if 'id' in request and (type(identity) not in (int, str)):
            return error(None, -32600, 'Invalid request ID')
        method = request.get('method')
        if not isinstance(method, str):
            return error(identity, -32600, 'Invalid method')
        params = request.get('params', {})
        if not isinstance(params, dict):
            return None if 'id' not in request else error(identity, -32602, 'Expected object params')
        if 'id' not in request:
            if method == 'notifications/initialized' and self.initialized:
                self.ready = True
            return None
        if method == 'ping':
            result = {}
        elif method == 'initialize':
            if self.initialized:
                return error(identity, -32600, 'Already initialized')
            if not isinstance(params.get('protocolVersion'), str) or not isinstance(params.get('capabilities'), dict) or not isinstance(params.get('clientInfo'), dict):
                return error(identity, -32602, 'Initialization fields required')
            self.initialized = True
            result = {'protocolVersion': VERSION, 'capabilities': {'tools': {'listChanged': False}},
                      'serverInfo': {'name': 'slopward', 'version': PACKAGE_VERSION},
                      'instructions': 'Read-only quality instructions; not output verification or model execution.'}
        elif not self.ready:
            return error(identity, -32002, 'Initialization and initialized notification required')
        elif method == 'tools/list':
            if params.get('cursor'):
                return error(identity, -32602, 'No pagination cursor supported')
            annotations = {'readOnlyHint': True, 'destructiveHint': False,
                           'idempotentHint': True, 'openWorldHint': False}
            result = {'tools': [
                {'name': 'slopward_modules', 'description': 'List bundled quality instruction modules.',
                 'inputSchema': {'type': 'object', 'properties': {}, 'additionalProperties': False},
                 'annotations': annotations},
                {'name': 'slopward_compose', 'description': 'Compose quality instructions; does not evaluate or rewrite outputs.',
                 'inputSchema': {'type': 'object', 'properties': {
                     'modules': {'type': 'array', 'items': {'type': 'string', 'enum': available_modules()}, 'uniqueItems': True},
                     'compact': {'type': 'boolean'},
                     'effort': {'type': 'string', 'enum': ['adaptive', 'light', 'standard', 'deep']},
                     'max_chars': {'type': 'integer', 'minimum': 100, 'maximum': 100000}}, 'additionalProperties': False},
                 'annotations': annotations}
            ]}
        elif method == 'tools/call':
            name = params.get('name')
            args = params.get('arguments', {})
            try:
                if name == 'slopward_modules':
                    if args != {}:
                        raise ValueError('no arguments expected')
                    value = {'modules': available_modules()}
                elif name == 'slopward_compose':
                    value = compose_request(args)
                else:
                    return error(identity, -32602, 'Unknown tool')
            except (ValueError, TypeError, OSError):
                return error(identity, -32602, 'Invalid tool arguments or unavailable bundled content')
            result = {'content': [{'type': 'text', 'text': json.dumps(value, ensure_ascii=False)}],
                      'structuredContent': value, 'isError': False}
        else:
            return error(identity, -32601, 'Method not found')
        return {'jsonrpc': '2.0', 'id': identity, 'result': result}


def main(argv=None):
    if argv:
        print('Usage: python slopward.py mcp (JSON-RPC stdio)', file=sys.stderr)
        return 0 if argv == ['--help'] else 2
    session = Session()
    while True:
        raw = sys.stdin.buffer.readline(LIMIT + 1)
        if not raw:
            return 0
        if len(raw) > LIMIT:
            print(json.dumps(error(None, -32600, 'Message too large')), flush=True)
            return 2
        try:
            response = session.handle(json.loads(raw))
        except (ValueError, UnicodeError):
            response = error(None, -32700, 'Parse error')
        if response is not None:
            print(json.dumps(response, ensure_ascii=False, allow_nan=False), flush=True)
