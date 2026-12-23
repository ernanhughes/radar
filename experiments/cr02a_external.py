"""One-off, fail-closed external CR-02A assessor. Never reads human or held-out labels."""
from __future__ import annotations
import hashlib,json,os,re,secrets,shutil,socket,subprocess,tempfile,time
from pathlib import Path
if __package__:
    from . import cr02a_opencode as op
else:
    import cr02a_opencode as op

PACKAGE='f1cd728f9a48c3ae1ea7d880acdd95f1327a1a434409163e4a33437ed9c0b7b0'
CONFIG={'model':op.MODEL,'small_model':op.MODEL,'enabled_providers':[op.PROVIDER],
        'permission':{'*':'deny'},'plugin':[],'mcp':{},'autoupdate':False,'share':'disabled'}
SECRET=re.compile(r'(?i)(?:\bsk-[a-z0-9_-]{20,}|\bgh[pousr]_[a-z0-9]{24,}|\bAKIA[A-Z0-9]{16}\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\b(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*[\"\']?[A-Za-z0-9_+/=-]{24,})')
ANCESTOR_NAMES=('AGENTS.md','opencode.json','opencode.jsonc','.opencode','.claude','.agents','.git')

def load_sample(path,authorization):
    if authorization!=PACKAGE:raise op.Blocked('authorization must match frozen package digest')
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PACKAGE:raise op.Blocked('frozen package digest mismatch')
    items=json.loads(raw)
    if not isinstance(items,list) or len(items)!=25 or len({i['finding_id'] for i in items})!=25:raise op.Blocked('unexpected sample size or identity')
    projected=[]
    for i in items:
        fields={k:i[k] for k in ('query','prior','finding')}
        if any(not isinstance(v,str) for v in fields.values()) or SECRET.search(' '.join(fields.values())):raise op.Blocked('invalid evidence or possible credential; do not dispatch')
        projected.append((i['finding_id'],op.make_prompt(fields)))
    return projected

def isolated_env(root):
    env={k:v for k,v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','COMSPEC','PATHEXT','SYSTEMDRIVE','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OPENCODE_API_KEY','OPENCODE_GO_API_KEY','SSL_CERT_FILE','SSL_CERT_DIR'}}
    if not (env.get('OPENCODE_API_KEY') or env.get('OPENCODE_GO_API_KEY')):raise op.Blocked('no approved API key in environment')
    for k,n in [('HOME','home'),('USERPROFILE','home'),('APPDATA','appdata'),('LOCALAPPDATA','localappdata'),('TEMP','temp'),('TMP','temp'),('XDG_DATA_HOME','data'),('XDG_CONFIG_HOME','config'),('XDG_CACHE_HOME','cache'),('XDG_STATE_HOME','state')]:
        p=root/n;p.mkdir(exist_ok=True);env[k]=str(p)
    config=root/'config'/'opencode';config.mkdir(exist_ok=True)
    (config/'opencode.json').write_text(json.dumps(CONFIG),encoding='utf-8')
    env.update(OPENCODE_CONFIG_DIR=str(config),OPENCODE_CONFIG_CONTENT=json.dumps(CONFIG),OPENCODE_PURE='1',OPENCODE_DISABLE_DEFAULT_PLUGINS='1',OPENCODE_DISABLE_PROJECT_CONFIG='1',OPENCODE_PERMISSION=json.dumps({'*':'deny'}),OPENCODE_DISABLE_EXTERNAL_SKILLS='1')
    return env

class Transport:
    def __init__(self,root):
        self.root=root;self.cwd=root/'work';self.cwd.mkdir()
        for p in (self.cwd,*self.cwd.parents):
            if any((p/n).exists() for n in ANCESTOR_NAMES):raise op.Blocked('work directory has ancestor configuration')
        self.env=isolated_env(root);self.exe=shutil.which('opencode')
        if not self.exe:raise op.Blocked('OpenCode not installed')
        self.server=None
        self.env['OPENCODE_PASSWORD']=secrets.token_urlsafe(32)
    def __enter__(self):
        # A fresh authenticated loopback server prevents consulting the user's
        # normal background service and avoids per-call standalone shutdown.
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        self.url=f'http://127.0.0.1:{port}'
        self.server=subprocess.Popen([self.exe,'serve','--hostname','127.0.0.1','--port',str(port)],cwd=self.cwd,env=self.env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            if self.server.poll() is not None:break
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.5):return self
            except OSError:time.sleep(.25)
        self.__exit__(None,None,None);raise op.Blocked('isolated authenticated loopback server did not start')
    def __exit__(self,*_):
        if self.server and self.server.poll() is None:
            self.server.terminate()
            try:self.server.wait(timeout=5)
            except subprocess.TimeoutExpired:self.server.kill();self.server.wait(timeout=5)
    def cli(self,args,prompt=None):
        if '--standalone' in args:
            if not self.server or self.server.poll() is not None:raise op.Blocked('isolated server unavailable')
            args=[x for x in args if x!='--standalone']+['--server',self.url]
        try:
            r=subprocess.run([self.exe,*args],input=(prompt or '').encode('utf-8'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=self.cwd,env=self.env,timeout=180,check=False)
        except (OSError,subprocess.TimeoutExpired,UnicodeError):raise op.Blocked('isolated CLI failed or timed out') from None
        if r.returncode:raise op.Blocked('isolated CLI returned nonzero status')
        return r.stdout.decode('utf-8',errors='strict')
    def preflight(self):
        version=self.cli(['--version']).strip()
        if version!='opencode v2.5.1':raise op.Blocked('unexpected CLI version; isolation must be requalified')
        # Verify effective configuration before any model dispatch.
        doc=json.loads(self.cli(['api','--standalone','config.get']))
        if not isinstance(doc,list) or len(doc)!=3:raise op.Blocked('unexpected configuration source list')
        documents=[d for d in doc if d.get('type')=='document']
        if len(documents)!=2 or {d.get('path') for d in documents}!={None,str(self.root/'config'/'opencode'/'opencode.json')}:raise op.Blocked('unexpected configuration source')
        model={'providerID':op.PROVIDER,'model':op.MODEL_ID}
        for d in documents:
            config=d.get('info',{})
            if config.get('model')!=model or config.get('agents')!={'title':{'model':model}} or config.get('permissions')!=[{'action':'*','resource':'*','effect':'deny'}] or config.get('policies')!=[{'action':'provider.use','resource':'*','effect':'deny'},{'action':'provider.use','resource':op.PROVIDER,'effect':'allow'}] or config.get('share')!='disabled' or config.get('update')!='disable':raise op.Blocked('effective isolation settings not verified')
            if config.get('plugins')!=[] or config.get('mcp')!={}:raise op.Blocked('unexpected effective plugin or MCP configuration')
        self.pricing()
    def pricing(self):
        op.synthetic_worker_price(op.worker_discovery(),True)
        listed=self.cli(['models','--standalone']);metadata=json.loads(self.cli(['api','--standalone','model.list']))
        op.synthetic_cli_price(listed,metadata,True)
        # A provider override is forbidden. When metadata exposes the endpoint,
        # make sure it remains on the official OpenCode HTTPS origin.
        from urllib.parse import urlparse
        for r in metadata.get('data',[]):
            if r.get('providerID')==op.PROVIDER and r.get('id')==op.MODEL_ID:
                base=r.get('settings',{}).get('baseURL')
                if base:
                    u=urlparse(base)
                    if u.scheme!='https' or u.hostname!='opencode.ai' or u.username or u.password or u.port not in (None,443):raise op.Blocked('unexpected resolved provider endpoint')
    def call(self,prompt):
        op.offer_receipt()
        start=time.perf_counter()
        # stdin, not a command-line argument, so excerpts are not exposed in process arguments.
        raw=self.cli(['run','--standalone','--format','json','--archived','--title','Radar isolated assessor','--model',op.MODEL],prompt)
        events=[json.loads(line) for line in raw.splitlines() if line.strip()]
        sessions={e['sessionID'] for e in events if isinstance(e.get('sessionID'),str)}
        if len(sessions)!=1 or not re.fullmatch(r'ses_[a-zA-Z0-9]+',next(iter(sessions))):raise op.Blocked('invalid session identity')
        exported=json.loads(self.cli(['session','export','--standalone',next(iter(sessions))]))
        label,receipt=op.validate_session(events,exported)
        users=[m for m in exported.get('messages',[]) if m.get('type')=='user']
        if len(users)!=1:raise op.Blocked('unexpected number of user messages')
        sent=users[0].get('text')
        if users[0].get('files')!=[] or sent not in (prompt,prompt+'\n'):raise op.Blocked('sent prompt not corroborated by session')
        receipt.update(seconds=time.perf_counter()-start,request_count=1,prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),session_text_sha256=hashlib.sha256(sent.encode()).hexdigest())
        return label,receipt

def journal(log,row):
    log.write(json.dumps(row,ensure_ascii=True)+'\n');log.flush();os.fsync(log.fileno())

def run(root,authorization,synthetic_only=False):
    out=root/'calibration-v2';attempts=out/'ai-opencode-attempts.jsonl'
    if not synthetic_only and ((out/'ai-labels.json').exists() or attempts.exists()):raise op.Blocked('previous AI assessment exists; no overwrite or retry')
    op.synthetic_worker_price(op.worker_discovery(),True)
    # The scratch profile contains only synthetic then authorized calibration sessions; no inherited user profile.
    base=Path('C:/workspace')
    base.mkdir(exist_ok=True)
    scratch=Path(tempfile.mkdtemp(prefix='radar-cr02a-',dir=base))
    with Transport(scratch) as transport:
        return assess_with_transport(transport,out,attempts,authorization,synthetic_only)

def assess_with_transport(transport,out,attempts,authorization,synthetic_only):
    transport.preflight()
    for name,item in op.PROBES:
        label,receipt=transport.call(op.make_prompt(item));op.verify_probe(name,label)
        print('Isolated synthetic probe passed:',name,flush=True)
    if synthetic_only:return 0
    transport.pricing()
    items=load_sample(out/'blinded-input.json',authorization)
    labels=[]
    with attempts.open('x',encoding='utf-8') as log:
        for index,(fid,prompt) in enumerate(items,1):
            journal(log,{'finding_id':fid,'status':'dispatch_intent_outcome_unknown','prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest()})
            try:
                label,receipt=transport.call(prompt)
                row={'finding_id':fid,'label':label,'seconds':receipt['seconds'],'model':op.MODEL,'usage':receipt['usage'],'receipt':receipt}
                labels.append(row);journal(log,{'status':'verified',**row})
                print(f'AI assessment {index}/25 verified',flush=True)
            except Exception as exc:
                journal(log,{'finding_id':fid,'status':'blocked','kind':type(exc).__name__})
                raise op.Blocked('historical assessment incomplete; no automatic retry') from None
    dest=out/'ai-labels.json'
    with dest.open('x',encoding='utf-8') as f:json.dump({'package_id':PACKAGE,'labels':labels},f,ensure_ascii=True,indent=2)
    print('AI assessment complete: 25/25; labels remain blinded',flush=True);return 0

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--synthetic-only',action='store_true');p.add_argument('--authorize-package');a=p.parse_args()
    if not a.synthetic_only and a.authorize_package!=PACKAGE:p.error('explicit matching package authorization required')
    try:return run(Path(__file__).parent/'local-results'/'cr02a',a.authorize_package,a.synthetic_only)
    except (op.Blocked,ValueError,KeyError,OSError) as exc:
        print('BLOCKED:',str(exc) if isinstance(exc,op.Blocked) else type(exc).__name__,flush=True);return 2

if __name__=='__main__':raise SystemExit(main())
