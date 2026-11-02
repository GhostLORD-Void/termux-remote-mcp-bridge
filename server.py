#!/usr/bin/env python3
"""Small stateless Streamable-HTTP MCP bridge for Termux."""
import json, os, pathlib, subprocess, platform, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HOST=os.getenv('MCP_HOST','127.0.0.1')
PORT=int(os.getenv('MCP_PORT','8765'))
TOKEN=os.environ.get('MCP_BEARER_TOKEN','')
ROOT=pathlib.Path(os.getenv('MCP_WORKSPACE',str(pathlib.Path.home()/'mcp-workspace'))).resolve()
ROOT.mkdir(parents=True,exist_ok=True)
PROTOCOL='2025-03-26'
TOOLS=[
 {'name':'device_info','description':'Return basic Termux host information.','inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
 {'name':'workspace_list','description':'List files in the bridge workspace.','inputSchema':{'type':'object','properties':{'path':{'type':'string','default':'.'}},'additionalProperties':False}},
 {'name':'workspace_read','description':'Read a UTF-8 text file inside the bridge workspace.','inputSchema':{'type':'object','properties':{'path':{'type':'string'}},'required':['path'],'additionalProperties':False}},
 {'name':'workspace_write','description':'Write a UTF-8 text file inside the bridge workspace.','inputSchema':{'type':'object','properties':{'path':{'type':'string'},'content':{'type':'string'}},'required':['path','content'],'additionalProperties':False}},
 {'name':'run_safe_command','description':'Run one read-only diagnostic command from a fixed allowlist. No shell, pipes, redirects, or arbitrary command execution.','inputSchema':{'type':'object','properties':{'command':{'type':'string','enum':['pwd','date','uname','whoami','df','uptime'] }},'required':['command'],'additionalProperties':False}}
]
def safe_path(value):
 p=(ROOT/value).resolve()
 if p!=ROOT and ROOT not in p.parents: raise ValueError('Path escapes workspace')
 return p
def call_tool(name,a):
 if name=='device_info': return {'platform':platform.platform(),'python':platform.python_version(),'workspace':str(ROOT)}
 if name=='workspace_list':
  p=safe_path(a.get('path','.'))
  if not p.is_dir(): raise ValueError('Not a directory')
  return [{'name':x.name,'type':'directory' if x.is_dir() else 'file'} for x in sorted(p.iterdir())]
 if name=='workspace_read':
  p=safe_path(a['path'])
  if not p.is_file(): raise ValueError('File not found')
  if p.stat().st_size>1024*1024: raise ValueError('File exceeds 1 MiB limit')
  return p.read_text(encoding='utf-8')
 if name=='workspace_write':
  p=safe_path(a['path']); p.parent.mkdir(parents=True,exist_ok=True)
  data=a['content']
  if len(data.encode())>1024*1024: raise ValueError('Content exceeds 1 MiB limit')
  p.write_text(data,encoding='utf-8'); return {'written':str(p.relative_to(ROOT)),'bytes':len(data.encode())}
 if name=='run_safe_command':
  cmd=a['command']
  if cmd not in {'pwd','date','uname','whoami','df','uptime'}: raise ValueError('Command not allowed')
  r=subprocess.run([cmd],capture_output=True,text=True,timeout=8,cwd=str(ROOT),env={'PATH':os.getenv('PATH',''),'HOME':os.getenv('HOME','')})
  return {'exit_code':r.returncode,'stdout':r.stdout[:12000],'stderr':r.stderr[:2000]}
 raise ValueError('Unknown tool')
class Handler(BaseHTTPRequestHandler):
 protocol_version='HTTP/1.1'
 def log_message(self,*args): pass
 def send_json(self,obj,status=200):
  b=json.dumps(obj).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.send_header('MCP-Protocol-Version',PROTOCOL); self.end_headers(); self.wfile.write(b)
 def do_GET(self):
  if urlparse(self.path).path=='/health': return self.send_json({'ok':True,'service':'termux-remote-mcp-bridge'})
  self.send_json({'error':'POST /mcp required'},404)
 def do_POST(self):
  if urlparse(self.path).path!='/mcp': return self.send_json({'error':'not found'},404)
  if not TOKEN or not secrets.compare_digest(self.headers.get('Authorization',''), 'Bearer '+TOKEN): return self.send_json({'error':'unauthorized'},401)
  try:
   n=int(self.headers.get('Content-Length','0'))
   if n<1 or n>2*1024*1024: return self.send_json({'error':'invalid body size'},413)
   req=json.loads(self.rfile.read(n)); method=req.get('method'); rid=req.get('id'); params=req.get('params') or {}
   if method=='notifications/initialized': self.send_response(202); self.send_header('Content-Length','0'); self.end_headers(); return
   if method=='initialize': result={'protocolVersion':PROTOCOL,'capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'termux-remote-mcp-bridge','version':'1.0.0'}}
   elif method=='ping': result={}
   elif method=='tools/list': result={'tools':TOOLS}
   elif method=='tools/call':
    try:
     out=call_tool(params.get('name',''),params.get('arguments') or {})
     result={'content':[{'type':'text','text':out if isinstance(out,str) else json.dumps(out,ensure_ascii=False)}],'isError':False}
    except Exception as e: result={'content':[{'type':'text','text':str(e)}],'isError':True}
   else:
    if rid is None: self.send_response(202); self.send_header('Content-Length','0'); self.end_headers(); return
    return self.send_json({'jsonrpc':'2.0','id':rid,'error':{'code':-32601,'message':'Method not found'}})
   if rid is None: self.send_response(202); self.send_header('Content-Length','0'); self.end_headers(); return
   self.send_json({'jsonrpc':'2.0','id':rid,'result':result})
  except Exception:
   self.send_json({'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Invalid request'}})
if __name__=='__main__':
 if not TOKEN: raise SystemExit('MCP_BEARER_TOKEN missing; run install.sh first')
 print(f'MCP bridge listening on {HOST}:{PORT}; workspace={ROOT}',flush=True)
 ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
