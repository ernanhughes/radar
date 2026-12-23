"""Local-only HTTP reference host. No model routes or external requests."""
from __future__ import annotations
import argparse, concurrent.futures, json, re, sqlite3, threading, secrets, hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit
from .state import Session, CATEGORIES
from .git_discovery import authorize
from .profiles import load_profiles

ROOT=Path(__file__).resolve().parent
class RadarServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,archive,feedback,repos=(),roam_origin=None,profiles=None,default_profile=None):
        super().__init__(address,Handler);self.archive=archive;self.repos=tuple(repos);self.profiles=profiles or {};self.default_profile=default_profile;self.feedback=feedback;self.sessions={};self.bridge_sessions={};self.roam_origin=roam_origin;self.bridge_token=secrets.token_urlsafe(32) if roam_origin else None;self.lock=threading.Lock();self.pool=concurrent.futures.ThreadPoolExecutor(max_workers=2)
    def session(self,key,create=False):
        with self.lock:
            if key in self.sessions:return self.sessions[key]
            if not create:return None
            if len(self.sessions)>=16:
                oldest=min(self.sessions.values(),key=lambda s:s.touched);oldest.cancel.set();self.sessions.pop(oldest.id)
            s=Session(self.archive,self.feedback,self.pool,self.repos,self.profiles,self.default_profile);self.sessions[s.id]=s;return s
    def bridge_session(self,key):
        with self.lock:
            if key not in self.bridge_sessions:
                if len(self.bridge_sessions)>=16:raise ValueError('Too many live conversations; restart Radar.')
                self.bridge_sessions[key]=(Session(self.archive,self.feedback,self.pool,self.repos,self.profiles,self.default_profile),0)
            return self.bridge_sessions[key]
    def server_close(self):
        with self.lock:
            for s in list(self.sessions.values())+[v[0] for v in self.bridge_sessions.values()]:s.cancel.set()
        self.pool.shutdown(wait=True,cancel_futures=True);super().server_close()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_):pass
    def _send(self,code,body,kind='application/json',cookie=None):
        if isinstance(body,dict):body=json.dumps(body,ensure_ascii=False).encode()
        self.send_response(code);self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if self.path.startswith('/bridge/') and self.server.roam_origin and self.headers.get('Origin')==self.server.roam_origin:
            self.send_header('Access-Control-Allow-Origin',self.server.roam_origin);self.send_header('Vary','Origin')
            self.send_header('Access-Control-Allow-Methods','POST, OPTIONS');self.send_header('Access-Control-Allow-Headers','Authorization, Content-Type')
            self.send_header('Access-Control-Allow-Private-Network','true')
        if cookie:self.send_header('Set-Cookie',f'radar_session={cookie}; HttpOnly; SameSite=Strict; Path=/')
        self.end_headers();self.wfile.write(body)
    def _host(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
    def _session(self,create=False):
        try:c=SimpleCookie(self.headers.get('Cookie',''));key=c['radar_session'].value if 'radar_session' in c else None
        except Exception:key=None
        return self.server.session(key,create)
    def do_GET(self):
        if not self._host():return self._send(403,{'error':'Local host required.'})
        if self.path=='/':
            s=self._session(True);return self._send(200,(ROOT/'index.html').read_bytes(),'text/html',s.id)
        if self.path in ('/app.js','/style.css'):
            return self._send(200,(ROOT/self.path[1:]).read_bytes(),'text/javascript' if self.path.endswith('.js') else 'text/css')
        if self.path=='/api/state':
            s=self._session();return self._send(200,s.view()) if s else self._send(401,{'error':'Reload the local page.'})
        return self._send(404,{'error':'Not found.'})
    def _bridge_origin(self):
        return self._host() and self.server.roam_origin and self.headers.get('Origin')==self.server.roam_origin
    def do_OPTIONS(self):
        if not self.path.startswith('/bridge/') or not self._bridge_origin():return self._send(403,{'error':'Bridge disabled or origin rejected.'})
        return self._send(200,{})
    def _bridge(self):
        if not self._bridge_origin() or not hmac.compare_digest(self.headers.get('Authorization','').encode(),f'Bearer {self.server.bridge_token}'.encode()):return self._send(403,{'error':'Bridge authorization required.'})
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=24000:raise ValueError('Invalid request size.')
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict):raise ValueError('Invalid request.')
            key=(d.get('session'),d.get('conversation'))
            if any(not isinstance(x,str) or not 1<=len(x)<=200 for x in key):raise ValueError('Invalid conversation identity.')
            if self.path not in ('/bridge/observe','/bridge/state','/bridge/action','/bridge/profile'):return self._send(404,{'error':'Not found.'})
            s,_=self.server.bridge_session(key)
            if self.path=='/bridge/observe':
                entry=d.get('entry_id')
                if type(entry) is not int or entry<=0:raise ValueError('Invalid entry identity.')
                with s.lock:
                    last=self.server.bridge_sessions[key][1]
                    if entry>last:
                        s.turn(d.get('text'),'user',True,consume_attachments=False)
                        self.server.bridge_sessions[key]=(s,entry)
            elif self.path=='/bridge/profile':s.select_profile(d.get('profile_id'),d.get('task',''),d.get('context_revision'))
            elif self.path=='/bridge/action':s.action(d.get('revision'),d.get('artifact_id'),d.get('finding_id'),d.get('action'))
            v=s.view();v.pop('turns',None);return self._send(200,v)
        except (ValueError,TypeError,KeyError) as e:return self._send(409,{'error':str(e) if isinstance(e,ValueError) else 'Invalid or stale bridge request.'})
        except (OSError,sqlite3.Error):return self._send(503,{'error':'Local source unavailable.'})
    def do_POST(self):
        if self.path.startswith('/bridge/'):return self._bridge()
        if not self._host() or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}' or self.headers.get('X-Radar-Local')!='1':return self._send(403,{'error':'Local same-origin request required.'})
        s=self._session()
        if not s:return self._send(401,{'error':'Reload the local page.'})
        try:
            n=int(self.headers.get('Content-Length',0));
            if not 0<n<=24000:raise ValueError('Invalid request size.')
            d=json.loads(self.rfile.read(n));
            if not isinstance(d,dict):raise ValueError('Invalid request.')
            if self.path=='/api/turn':
                with s.lock:
                    if d.get('revision')!=s.revision or (s.profiles and d.get('context_revision')!=s.context_revision):raise ValueError('Stale conversation; refresh.')
                    s.turn(d.get('text'),d.get('role'),d.get('enabled'))
            elif self.path=='/api/profile':s.select_profile(d.get('profile_id'),d.get('task',''),d.get('context_revision'))
            elif self.path=='/api/action':s.action(d.get('revision'),d.get('artifact_id'),d.get('finding_id'),d.get('action'))
            elif self.path=='/api/new':
                s.cancel.set();s=self.server.session(None,True);return self._send(200,s.view(),cookie=s.id)
            else:return self._send(404,{'error':'Not found.'})
            return self._send(200,s.view())
        except (ValueError,TypeError,KeyError) as e:return self._send(409,{'error':str(e) if isinstance(e,ValueError) else 'Invalid request.'})
        except (OSError, sqlite3.Error):return self._send(503,{'error':'Local evidence or feedback storage unavailable.'})

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--port',type=int,default=8796);parser.add_argument('--archive',type=Path,default=Path(r'C:\Projects\history\var\history.sqlite'));parser.add_argument('--git-repo',type=Path,action='append',default=[],help='Explicitly authorised repository root (repeatable)');parser.add_argument('--roam-origin',help='Opt-in exact local Pi Roam web origin');parser.add_argument('--profiles',type=Path,help='Explicitly authorize YAML profiles in this directory');parser.add_argument('--profile',help='Default profile ID');parser.add_argument('--colors',type=Path,help='Optional JSON mapping category keys to #RRGGBB colors');args=parser.parse_args()
    if not args.archive.is_file():parser.error('History archive does not exist; set --archive')
    if args.colors:
        colors=json.loads(args.colors.read_text(encoding='utf-8-sig'))
        if not isinstance(colors,dict) or any(k not in CATEGORIES or not isinstance(v,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',v) for k,v in colors.items()):parser.error('Invalid category colors')
        for k,v in colors.items():CATEGORIES[k]['color']=v
    if args.roam_origin:
        o=urlsplit(args.roam_origin)
        if o.scheme!='http' or o.hostname not in ('127.0.0.1','localhost') or not o.port or args.roam_origin!=f'http://{o.hostname}:{o.port}':parser.error('Roam origin must be exact http://127.0.0.1:PORT or http://localhost:PORT')
    profiles={}
    if args.profiles or args.profile:
        if args.git_repo:parser.error('Use profiles or legacy --git-repo, not both')
        try:profiles=load_profiles(args.profiles or ROOT.parent/'profiles')
        except (ValueError,ImportError) as e:parser.error(str(e))
        if args.profile not in profiles:parser.error('Choose an available --profile: '+', '.join(profiles))
    repos=[authorize(p) for p in args.git_repo]
    if len(repos)>4:parser.error('At most four authorised repositories')
    with RadarServer(('127.0.0.1',args.port),args.archive,ROOT.parent/'radar-local'/'feedback.jsonl',repos,args.roam_origin,profiles,args.profile) as server:
        print(f'Cognitive Radar: http://127.0.0.1:{server.server_port} (Ctrl+C to stop)',flush=True)
        if server.bridge_token:print(f'Pi Roam bridge token (private): {server.bridge_token}',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
