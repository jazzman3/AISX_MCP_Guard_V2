import os, json, asyncio, hmac, time, sqlite3, hashlib
from pathlib import Path
from contextlib import contextmanager
from jsonschema import validate
REGISTRY = json.loads(Path(os.getenv('REGISTRY','registry.json')).read_text())
DB=os.getenv('DB','data/audit.db')
@contextmanager
def db():
    Path(DB).parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(DB,timeout=10) as c:
        c.execute('CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, ts REAL, actor TEXT, tool TEXT, outcome TEXT, digest TEXT)')
        yield c

def audit(actor,tool,outcome,args):
    digest=hashlib.sha256(json.dumps(args,sort_keys=True).encode()).hexdigest()
    with db() as c: c.execute('INSERT INTO audit(ts,actor,tool,outcome,digest) VALUES(?,?,?,?,?)',(time.time(),getattr(actor,'subject',str(actor)),tool,outcome,digest))

def authorize(actor, server, tool, args):
    entry=REGISTRY.get(server,{}).get('tools',{}).get(tool)
    if not entry or actor not in entry['roles']: raise PermissionError('Tool denied')
    if len(json.dumps(args))>16000: raise ValueError('Arguments too large')
    validate(args,entry['schema'])

async def invoke(actor,server,tool,args):
    try:
        authorize(actor,server,tool,args)
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
        async with asyncio.timeout(20):
            async with streamablehttp_client(os.getenv('MCP_URL',REGISTRY[server]['url'])) as (read,write,_):
                async with ClientSession(read,write) as session:
                    await session.initialize()
                    listing=await session.list_tools()
                    if tool not in {item.name for item in listing.tools}: raise RuntimeError('Tool not advertised')
                    result=await session.call_tool(tool,args)
        if result.isError: raise RuntimeError('Upstream tool failed')
        output=result.model_dump(mode='json')
        if len(json.dumps(output))>64000: raise ValueError('Output too large')
    except Exception:
        audit(actor,f'{server}.{tool}','denied_or_failed',args); raise
    audit(actor,f'{server}.{tool}','success',args)
    return output

def schemas(actor):
    return [(s,t,e) for s,v in REGISTRY.items() for t,e in v['tools'].items() if actor in e['roles']]
