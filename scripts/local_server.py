"""Opt-in loopback HTTP instruction service, not an AI inference service."""
import argparse
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import sys
from context import compose, available_modules

LIMIT = 16384


def compose_request(body):
    if not isinstance(body, dict) or set(body) - {'modules', 'compact', 'effort', 'max_chars'}:
        raise ValueError('expected modules, compact, effort and/or max_chars only')
    return compose(**body)


def make_server(port, token):
    if type(port) is not int or not 0 <= port <= 65535:
        raise ValueError('invalid port')
    if not isinstance(token, str) or len(token) < 24 or not token.isascii() or any(c.isspace() for c in token):
        raise ValueError('SLOPWARD_API_TOKEN must contain at least 24 non-whitespace ASCII characters')

    class Handler(BaseHTTPRequestHandler):
        server_version = 'Slopward/5'
        sys_version = ''

        def setup(self):
            super().setup()
            self.connection.settimeout(5)

        def log_message(self, *_):
            pass  # No request bodies, credentials or paths in logs.

        def send_json(self, code, value):
            data = json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Connection', 'close')
            self.end_headers()
            self.wfile.write(data)
            self.close_connection = True

        def authorized(self):
            # This is for local CLI clients. Browser origins and DNS-rebinding hosts are refused.
            expected_hosts = {f'127.0.0.1:{self.server.server_port}',
                              f'localhost:{self.server.server_port}'}
            if self.headers.get('Origin') is not None or self.headers.get('Host') not in expected_hosts:
                self.send_json(403, {'error': 'local non-browser clients only'})
                return False
            value = self.headers.get('Authorization', '')
            try:
                ok = hmac.compare_digest(value.encode('utf-8'), ('Bearer ' + token).encode('utf-8'))
            except UnicodeError:
                ok = False
            if not ok:
                self.send_json(401, {'error': 'bearer token required'})
            return ok

        def do_GET(self):
            if not self.authorized():
                return
            if self.path == '/v1/modules':
                self.send_json(200, {'modules': available_modules()})
            elif self.path == '/v1/prompt':
                self.send_json(200, compose())
            else:
                self.send_json(404, {'error': 'unknown endpoint'})

        def do_POST(self):
            if not self.authorized():
                return
            if self.path != '/v1/compose':
                self.send_json(404, {'error': 'unknown endpoint'})
                return
            try:
                if self.headers.get('Transfer-Encoding'):
                    raise ValueError('streamed bodies are unsupported')
                if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                    raise ValueError('Content-Type must be application/json')
                n = int(self.headers.get('Content-Length', '-1'))
                if not 0 < n <= LIMIT:
                    self.send_json(413, {'error': 'body must be from 1 to 16384 bytes'})
                    return
                raw = self.rfile.read(n)
                if len(raw) != n:
                    raise ValueError('incomplete body')
                self.send_json(200, compose_request(json.loads(raw)))
            except (ValueError, TypeError, UnicodeError, TimeoutError, OSError):
                self.send_json(400, {'error': 'invalid compose request'})

    return HTTPServer(('127.0.0.1', port), Handler)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', type=int, default=8765)
    a = p.parse_args(argv)
    try:
        server = make_server(a.port, os.environ.get('SLOPWARD_API_TOKEN', ''))
        print(f'Slopward instruction service at http://127.0.0.1:{server.server_port}; '
              'Ctrl+C to stop. No model calls or file operations.', file=sys.stderr)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0
    except (ValueError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
