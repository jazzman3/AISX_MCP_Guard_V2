import pytest, time, jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from types import SimpleNamespace
from fastapi.testclient import TestClient
import core, security
from app import app
@pytest.fixture
def setup(monkeypatch,tmp_path):
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    monkeypatch.setenv('OIDC_ISSUER','https://id.example/')
    monkeypatch.setenv('OIDC_AUDIENCE','aisx-api')
    monkeypatch.setenv('OIDC_JWKS_URL','https://id.example/jwks')
    monkeypatch.setattr(security,'jwks_client',lambda url:SimpleNamespace(get_signing_key_from_jwt=lambda token:SimpleNamespace(key=key.public_key())))
    monkeypatch.setattr(core,'DB',str(tmp_path/'audit.db'))
    def headers(role='AISX.Analyst',**extra):
        claims=dict(iss='https://id.example/',aud='aisx-api',sub='user-1',iat=int(time.time()),exp=int(time.time())+300,roles=[role]); claims.update(extra)
        return {'Authorization':'Bearer '+jwt.encode(claims,key,algorithm='RS256')}
    return TestClient(app),headers

def test_auth(setup): assert setup[0].get('/tools').status_code==401
@pytest.mark.parametrize('claim',[{'aud':'wrong'},{'iss':'https://wrong/'},{'exp':1},{'roles':'AISX.Admin'}])
def test_invalid(setup,claim):
    c,h=setup; assert c.get('/tools',headers=h(**claim)).status_code==401

def test_role(setup):
    c,h=setup; assert c.get('/tools',headers=h('unknown')).status_code==403
    assert len(c.get('/tools',headers=h()).json())==1
    assert c.get('/audit',headers=h()).status_code==403
    assert c.post('/invoke',headers=h(),json={'server':'knowledge','tool':'service_status'}).status_code==403

def test_schema():
    with pytest.raises(Exception): core.authorize('analyst','knowledge','search_knowledge',{'query':'x','extra':1})

def test_audit(setup):
    c,h=setup; core.audit(security.Principal('admin','user-1'),'test','success',{'secret':'hidden'})
    r=c.get('/audit',headers=h('AISX.Admin')); assert r.status_code==200 and 'hidden' not in r.text and 'user-1' in r.text

def test_headers(setup): assert 'frame-ancestors' in setup[0].get('/').headers['content-security-policy']
def test_demo_off(setup,monkeypatch):
    monkeypatch.delenv('PUBLIC_DEMO',raising=False); assert setup[0].post('/demo',json={}).status_code==404
