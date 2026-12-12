import os, time, asyncio, re
from collections import deque
from fastapi import HTTPException, Header, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
import jwt
from jwt import PyJWKClient
from functools import lru_cache
from urllib.parse import urlparse

@lru_cache(maxsize=4)
def jwks_client(url):
    return PyJWKClient(url, cache_jwk_set=True, lifespan=300, timeout=5)

async def identity(authorization: str=Header(default='')):
    if not authorization.startswith('Bearer ') or len(authorization)>16000:
        raise HTTPException(401,'Bearer access token required')
    token=authorization[7:]
    issuer=os.getenv('OIDC_ISSUER',''); audience=os.getenv('OIDC_AUDIENCE',''); url=os.getenv('OIDC_JWKS_URL','')
    if not all([issuer,audience,url]) or any(urlparse(x).scheme!='https' for x in [issuer,url]):
        raise HTTPException(503,'Identity provider not configured')
    try:
        key=await asyncio.to_thread(jwks_client(url).get_signing_key_from_jwt,token)
        claims=jwt.decode(token,key.key,algorithms=['RS256'],issuer=issuer,audience=audience,options={'require':['exp','iat','iss','aud','sub']},leeway=15)
        roles=claims.get('roles',[])
        if not isinstance(roles,list): raise ValueError('roles')
        role='admin' if 'AISX.Admin' in roles else 'analyst' if 'AISX.Analyst' in roles else None
        if not role: raise HTTPException(403,'Assigned application role required')
        return Principal(role,claims['sub'])
    except HTTPException: raise
    except Exception: raise HTTPException(401,'Invalid access token')

class Principal(str):
    def __new__(cls,role,subject):
        obj=super().__new__(cls,role); obj.subject=subject; return obj

class SecurityMiddleware(BaseHTTPMiddleware):
    def __init__(self,app):
        super().__init__(app); self.requests=deque(); self.slots=asyncio.Semaphore(8)
    async def dispatch(self,request:Request,call_next):
        def reject(code,msg): return JSONResponse({'detail':msg},status_code=code)
        if request.method=='POST':
            if request.headers.get('content-type','').split(';')[0]!='application/json': return reject(415,'JSON required')
            try:
                if int(request.headers.get('content-length','0'))>32768: return reject(413,'Body too large')
            except ValueError: return reject(400,'Invalid length')
            if not request.headers.get('content-length') or request.headers.get('transfer-encoding'): return reject(411,'Content length required')
        if request.url.path not in ('/health','/','/ui.js','/style.css'):
            now=time.monotonic()
            while self.requests and self.requests[0]<now-60: self.requests.popleft()
            if len(self.requests)>=int(os.getenv('REQUESTS_PER_MINUTE','120')): return reject(429,'Global request limit reached')
            self.requests.append(now)
        try:
            async with asyncio.timeout(65):
                async with self.slots: response=await call_next(request)
        except TimeoutError: return reject(504,'Request timed out')
        response.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"})
        if os.getenv('HTTPS_ONLY')=='1': response.headers['Strict-Transport-Security']='max-age=31536000'
        return response
