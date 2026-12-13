import asyncio
import importlib.util
from pathlib import Path

from backend import http_guard as module

async def run(headers,parts):
    sent=[]; called=False
    async def app(scope,receive,send):
        nonlocal called
        called=True
        message=await receive()
        await send({'type':'http.response.start','status':200,'headers':[]})
        await send({'type':'http.response.body','body':message['body']})
    async def receive(): return parts.pop(0)
    async def send(value): sent.append(value)
    await module.HttpGuard(app,max_body_bytes=8)({'type':'http','method':'POST','headers':headers},receive,send)
    return sent,called

async def main():
    passed=0
    for headers,parts,expected,called in [
      ([(b'host',b'localhost')],[{'type':'http.request','body':b'abc'}],200,True),
      ([(b'content-length',b'9')],[],413,False),
      ([],[{'type':'http.request','body':b'12345','more_body':True},{'type':'http.request','body':b'6789'}],413,False),
      ([(b'host',b'localhost/secret')],[],400,False),
      ([(b'host',b'evil.example')],[],400,False),
      ([(b'content-length',b'not-a-number')],[],400,False),
      ([(b'host',b'127.0.0.1:8101')],[{'type':'http.request','body':b'a','more_body':True},{'type':'http.request','body':b'b'}],200,True),
    ]:
        messages,did_call=await run(headers,parts)
        assert messages[0]['status']==expected
        assert did_call==called
        assert dict(messages[0]['headers'])[b'x-content-type-options']==b'nosniff'
        passed+=1
    print(f'{passed} request-boundary cases passed')

def test_request_boundary():
    asyncio.run(main())
