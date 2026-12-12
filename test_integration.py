import os,sys,subprocess,time,socket,asyncio
import pytest
import core
from fastapi.testclient import TestClient
from app import app
@pytest.mark.integration
def test_live_mcp(monkeypatch,tmp_path):
    # No mocks: real SDK server, HTTP transport, initialization, list and call.
    import mcp
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    env={**os.environ,'MCP_BIND_HOST':'127.0.0.1','MCP_PORT':str(port)}
    proc=subprocess.Popen([sys.executable,'knowledge.py'],env=env)
    try:
        for _ in range(100):
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.1): break
            except OSError: time.sleep(.1)
        else: pytest.fail('MCP server failed to start')
        monkeypatch.setenv('MCP_URL',f'http://127.0.0.1:{port}/mcp')
        monkeypatch.setenv('PUBLIC_DEMO','1'); monkeypatch.setattr(core,'DB',str(tmp_path/'audit.db'))
        c=TestClient(app); r=c.post('/demo',json={}); assert r.status_code==200,r.text
        assert 'security' in r.text and r.json()['synthetic']
        result=asyncio.run(core.invoke('admin','knowledge','service_status',{})); assert 'operational' in str(result)
        with pytest.raises(PermissionError): asyncio.run(core.invoke('analyst','knowledge','service_status',{}))
    finally:
        proc.terminate(); proc.wait(timeout=10)
