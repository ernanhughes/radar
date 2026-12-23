import json, tempfile, threading, time, unittest, urllib.request, urllib.error, subprocess
from pathlib import Path
from radar_app.git_discovery import authorize,discover_git,revalidate_git
from radar_app.server import RadarServer
from test_radar_app import fixture

class Radar02Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.archive=self.root/'archive.sqlite';fixture(self.archive)
  self.repo=self.root/'writer';self.repo.mkdir()
  def git(*args):return subprocess.check_output(['git','-C',str(self.repo),*args],stderr=subprocess.DEVNULL)
  git('init');git('config','user.name','Fixture');git('config','user.email','fixture@example.invalid')
  for i in range(3):
   (self.repo/'writer.txt').write_text(str(i));git('add','writer.txt');git('commit','-m',f'Writer lexical retrieval revision {i}')
  self.repo=authorize(self.repo)
 def tearDown(self):self.tmp.cleanup()
 def test_git_scope_and_resolution(self):
  self.assertFalse(discover_git([self.repo],'last commits on other',threading.Event())[0])
  rows,scope=discover_git([self.repo],'last commits on Writer',threading.Event())
  self.assertEqual(len(rows),3);self.assertEqual(rows[0]['measurements']['recency_rank'],1);self.assertTrue(all(revalidate_git([self.repo],f) for f in rows))
  self.assertFalse(revalidate_git([],rows[0]))
 def test_bridge_scope_dedup_and_no_injection(self):
  origin='http://127.0.0.1:8899'
  with RadarServer(('127.0.0.1',0),self.archive,self.root/'feedback.jsonl',[self.repo],origin) as server:
   thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
   def call(path,body,token=None,where=origin):
    req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/bridge/{path}',data=json.dumps(body).encode(),headers={'Origin':where,'Authorization':'Bearer '+(token if token is not None else server.bridge_token),'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)
   try:
    key={'session':'s','conversation':'c'}
    for t,o in [('wrong',origin),(server.bridge_token,'http://127.0.0.1:9999')]:
     with self.assertRaises(urllib.error.HTTPError) as err:call('state',key,t,o)
     self.assertEqual(err.exception.code,403)
    body={**key,'entry_id':1,'text':'Writer lexical retrieval project'}
    a=call('observe',body)
    self.assertEqual(a['snapshot']['conversation_revision'],1);self.assertNotIn('turns',a)
    b=call('observe',body);self.assertEqual(b['snapshot']['conversation_revision'],1)
    for _ in range(150):
     b=call('state',key)
     if b['snapshot']['status']!='searching':break
     time.sleep(.025)
    self.assertEqual(b['snapshot']['status'],'ready')
    self.assertEqual({f['source_type'] for f in b['snapshot']['findings']},{'history','code'})
    f=b['snapshot']['findings'][0]
    c=call('action',{**key,'revision':1,'artifact_id':b['artifact_ref']['artifact_id'],'finding_id':f['id'],'action':'attach'});self.assertEqual(len(c['attachments']),1)
    d=call('observe',{**body,'entry_id':2});self.assertFalse(d['attachments'])
    s=server.bridge_sessions[('s','c')][0];self.assertEqual(s.turns[-1]['context'],[])
    self.assertNotIn('incorporated',(self.root/'feedback.jsonl').read_text())
    e=call('state',{'session':'s','conversation':'different'});self.assertEqual(e['snapshot']['conversation_revision'],0)
   finally:server.shutdown()

if __name__=='__main__':unittest.main()
