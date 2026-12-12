from mcp.server.fastmcp import FastMCP
import os
from mcp.server.transport_security import TransportSecuritySettings
mcp=FastMCP('AISX knowledge',host=os.getenv('MCP_BIND_HOST','0.0.0.0'),port=int(os.getenv('MCP_PORT','8001')),stateless_http=True,json_response=True,transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True,allowed_hosts=os.getenv('MCP_ALLOWED_HOSTS','knowledge:8001,127.0.0.1:*,localhost:*').split(','),allowed_origins=[]))
DOCS={'onboarding':'New hires request access through IT. Managers approve role assignments.', 'security':'Report suspected incidents to security operations. Never share credentials.', 'retention':'Demo records are retained for 90 days.'}
@mcp.tool()
def search_knowledge(query: str) -> list[dict]:
    """Search synthetic internal policy documents."""
    words=set(query.lower().split())
    return [{'source':k,'text':v} for k,v in DOCS.items() if words & set((k+' '+v.lower()).split())]
@mcp.tool()
def service_status() -> dict:
    """Return synthetic service health."""
    return {'status':'operational','source':'demo-monitor','synthetic':True}
if __name__=='__main__': mcp.run(transport='streamable-http')
