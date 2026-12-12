# Single-instance synthetic demo: MCP server binds loopback only.
import subprocess,sys,os,signal,time
children=[]
def stop(*_):
    for child in children: child.terminate()
    for child in children:
        try: child.wait(timeout=5)
        except subprocess.TimeoutExpired: child.kill()
    sys.exit(0)
signal.signal(signal.SIGTERM,stop); signal.signal(signal.SIGINT,stop)
os.environ['MCP_BIND_HOST']='127.0.0.1'
children.append(subprocess.Popen([sys.executable,'knowledge.py']))
children.append(subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','0.0.0.0','--port',os.getenv('PORT','8000'),'--limit-concurrency','32']))
while all(c.poll() is None for c in children): time.sleep(1)
for c in children:
    if c.poll() is None: c.terminate()
sys.exit(1)
