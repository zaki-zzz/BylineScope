"""Optional Codex CLI call for an explicit user request on a public PDF."""
from pathlib import Path
import json,os,subprocess,tempfile,shutil
def executable():
 if os.name=='nt' and not shutil.which('codex.exe'):
  npm=Path(os.environ.get('APPDATA',''))/'npm/node_modules/@openai/codex/node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe'
  if npm.is_file():return str(npm)
 return shutil.which('codex.exe' if os.name=='nt' else 'codex')
def generate(binary,schema,msg):
 with tempfile.TemporaryDirectory(prefix='claim-review-') as td:
  schemaPath=Path(td)/'format.json'
  resultPath=Path(td)/'out.json'
  schemaPath.write_text(json.dumps(schema),'utf8')
  args=[binary,'exec','--ephemeral','--ignore-user-config','--skip-git-repo-check','--sandbox','read-only','-c','model_reasoning_effort="high"','--output-schema',str(schemaPath),'--output-last-message',str(resultPath),'-']
  env={k:v for k,v in os.environ.items() if k not in {'OPENAI_API_KEY','CODEX_API_KEY','OPENAI_BASE_URL'}}
  p=subprocess.run(args,input=msg.encode(),cwd=td,env=env,capture_output=True,timeout=155,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  if p.returncode or not resultPath.exists():
   if __name__=='__main__':print(str(p.returncode),[x[:115]for x in p.stderr.decode(errors='ignore').splitlines() if x.startswith(('ERROR:','error:','Error:','error ')) or 'rejected' in x.lower() or 'status 4' in x.lower()][-4:])
   raise RuntimeError('unavailable')
  r=json.loads(resultPath.read_bytes())
 return r
