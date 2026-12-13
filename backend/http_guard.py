"""Small ASGI request boundary for local portfolio APIs.

Limits are applied before JSON/multipart parsing. Logs never contain headers,
query strings, bodies, paths, credentials, document content or source code.
"""
import json
import logging
import re
import time
from uuid import uuid4

LOGGER = logging.getLogger('portfolio.http')
LOGGER.setLevel(logging.INFO)
if not LOGGER.handlers:
    LOGGER.addHandler(logging.StreamHandler())
LOGGER.propagate = False
HOST = re.compile(r'^(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:]+\])(?::[0-9]{1,5})?$')


class HttpGuard:
    def __init__(self, app, max_body_bytes: int = 3_000_000):
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        started = time.perf_counter()
        request_id = uuid4().hex
        status = 500
        headers = dict(scope.get('headers', []))

        async def guarded_send(message):
            nonlocal status
            if message['type'] == 'http.response.start':
                status = message['status']
                message = dict(message)
                response_headers = list(message.get('headers', []))
                response_headers.extend([
                    (b'x-request-id', request_id.encode('ascii')),
                    (b'x-content-type-options', b'nosniff'),
                    (b'x-frame-options', b'DENY'),
                    (b'referrer-policy', b'no-referrer'),
                    (b'permissions-policy', b'camera=(), microphone=(), geolocation=()'),
                ])
                message['headers'] = response_headers
            await send(message)

        async def reject(code, detail):
            body = json.dumps({'detail': detail, 'request_id': request_id}).encode()
            await guarded_send({'type':'http.response.start', 'status':code, 'headers':[(b'content-type',b'application/json')]})
            await guarded_send({'type':'http.response.body', 'body':body})

        try:
            raw_host = headers.get(b'host', b'localhost').decode('latin-1')
            if not HOST.fullmatch(raw_host):
                return await reject(400, 'Invalid Host header')
            # Browser DNS-rebinding protection for the default local deployment.
            # Reverse-proxy deployment requires explicitly setting allowed hosts.
            import os
            allowed = {v.strip().lower() for v in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1],testserver').split(',')}
            hostname = raw_host.rsplit(':', 1)[0] if re.search(r':\d+$',raw_host) else raw_host
            if hostname.lower() not in allowed:
                return await reject(400, 'Host is not configured in ALLOWED_HOSTS')
            length = headers.get(b'content-length')
            if length is not None:
                if not length.isdigit():
                    return await reject(400, 'Invalid Content-Length')
                if int(length) > self.max_body_bytes:
                    return await reject(413, 'Request exceeds configured body limit')
            body_parts = []
            total = 0
            while True:
                message = await receive()
                if message['type'] == 'http.disconnect':
                    return
                chunk = message.get('body', b'')
                total += len(chunk)
                if total > self.max_body_bytes:
                    return await reject(413, 'Request exceeds configured body limit')
                body_parts.append(chunk)
                if not message.get('more_body', False):
                    break
            body = b''.join(body_parts)
            delivered = False

            async def replay():
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {'type':'http.request', 'body':body, 'more_body':False}
                return await receive()

            await self.app(scope, replay, guarded_send)
        finally:
            LOGGER.info(json.dumps({'event':'http_request', 'request_id':request_id, 'method':scope.get('method'), 'status':status, 'duration_ms':round((time.perf_counter()-started)*1000,3)}, separators=(',',':')))
