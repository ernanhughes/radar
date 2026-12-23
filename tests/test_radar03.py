import json, tempfile, threading, time, unittest, urllib.request, urllib.error, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import yaml
from radar_app.profiles import load_profile, load_profiles
from radar_app.state import Session
from radar_app.server import RadarServer
from radar_app.discovery import discover
from test_radar_app import fixture

class ContextTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();self.archive=self.root/'archive.sqlite';fixture(self.archive)
  self.repo=self.root/'writer';self.repo.mkdir()
  def git(*args):return subprocess.check_output(['git','-C',str(self.repo),*args],stderr=subprocess.DEVNULL)
  git('init');git('config','user.name','Fixture');git('config','user.email','fixture@example.invalid');git('commit','--allow-empty','-m','Writer lexical retrieval revision')
  self.pdir=self.root/'profiles';self.pdir.mkdir()
  self.m={'version':1,'profile':{'id':'writer','name':'Writer','mode':'engineering'},'context':{'project':'writer','root':str(self.repo),'objectives':['Maintain Writer'],'authorized_directories':[str(self.repo)],'documents':[]},'sources':{'history':{'enabled':True,'topics':['radar']},'git':{'enabled':True,'repositories':[str(self.repo)]}},'discovery':{'max_findings':5,'priority':['git','history'],'history_seconds':4,'git_seconds':4},'presentation':{'collapsed_by_default':True,'refresh':'turn_boundary'}}
  self.file=self.pdir/'writer.yaml';self.write();self.m['profile']['id']='research';self.m['sources']['git']['enabled']=False;self.m['sources']['history']['topics']=['nonexistent'];self.m['sources']['git']['repositories']=[];(self.pdir/'research.yaml').write_text(yaml.safe_dump(self.m));self.profiles=load_profiles(self.pdir)
 def write(self):self.file.write_text(yaml.safe_dump(self.m),encoding='utf-8')
 def tearDown(self):self.tmp.cleanup()
 def wait(self,s):
  for _ in range(250):
   x=s.view()
   if x['snapshot']['status']!='searching':return x
   time.sleep(.02)
  self.fail('search not completed')
 def test_validated_profiles_and_fail_closed(self):
  self.assertEqual(self.profiles['writer'].repos,(self.repo,));self.assertFalse(self.profiles['research'].git)
  self.m['context']['authorized_directories']=[str(self.pdir)];self.write()
  with self.assertRaises(ValueError):load_profile(self.file)
  self.file.write_text('version: 1\nversion: 1\n')
  with self.assertRaisesRegex(ValueError,'Duplicate'):load_profile(self.file)
  with ThreadPoolExecutor(1) as pool:
   with self.assertRaises(ValueError):Session(self.archive,self.root/'f',pool,profiles=self.profiles,default_profile='unknown')
 def test_profile_scope_task_and_stale_evidence(self):
  with ThreadPoolExecutor(1) as pool:
   s=Session(self.archive,self.root/'f',pool,profiles=self.profiles,default_profile='writer');s.turn('What were the last commits?','user',True)
   x=self.wait(s);self.assertEqual({f['source_type'] for f in x['snapshot']['findings']},{'code'});self.assertEqual(x['snapshot']['context_profile']['id'],'writer');self.assertEqual(x['snapshot']['authorized_scope']['repositories'],[str(self.repo)])
   f=x['snapshot']['findings'][0];s.action(1,x['artifact_ref']['artifact_id'],f['id'],'attach');s.select_profile('research','Project radar lexical retrieval',0);y=self.wait(s)
   self.assertEqual(y['snapshot']['context_profile']['id'],'research');self.assertEqual(y['snapshot']['context_revision'],1);self.assertEqual(y['snapshot']['authorized_scope']['repositories'],[]);self.assertFalse(y['attachments']);self.assertFalse(y['snapshot']['findings']);self.assertEqual(len(y['turns']),1);self.assertFalse(y['turns'][0]['context'])
   with self.assertRaises(ValueError):s.action(1,x['artifact_ref']['artifact_id'],f['id'],'attach')
   with self.assertRaises(ValueError):s.select_profile('writer','',0)
   s.select_profile('writer','Project radar lexical retrieval',1);z=self.wait(s);self.assertEqual({f['source_type'] for f in z['snapshot']['findings']},{'history','code'});self.assertEqual(z['snapshot']['session_context']['task'],'Project radar lexical retrieval')
 def test_cancel_late_result(self):
  entered=threading.Event();release=threading.Event()
  def slow(*args):
   entered.set();release.wait(3);return [{'id':'stale'}],{},'ready'
  with ThreadPoolExecutor(1) as pool:
   s=Session(self.archive,self.root/'f',pool,profiles=self.profiles,default_profile='writer')
   with patch('radar_app.state.search',side_effect=slow):
    s.turn('Current task','user',True);self.assertTrue(entered.wait(1));s.turn('Disabled','user',False);s.select_profile('research','',0);release.set()
   pool.shutdown();self.assertEqual(s.view()['snapshot']['status'],'disabled');self.assertFalse(s.view()['snapshot']['findings'])
 def test_bridge_profile_switch(self):
  origin='http://127.0.0.1:8899'
  with RadarServer(('127.0.0.1',0),self.archive,self.root/'feedback',roam_origin=origin,profiles=self.profiles,default_profile='writer') as server:
   threading.Thread(target=server.serve_forever,daemon=True).start()
   def call(path,body):
    req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/bridge/{path}',data=json.dumps({'session':'one','conversation':'one',**body}).encode(),headers={'Origin':origin,'Authorization':'Bearer '+server.bridge_token,'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as r:return json.load(r)
   try:
    x=call('state',{});self.assertEqual(x['snapshot']['context_profile']['id'],'writer');self.assertEqual(len(x['profiles']),2)
    y=call('profile',{'profile_id':'research','task':'Task','context_revision':0});self.assertEqual(y['snapshot']['context_profile']['id'],'research');self.assertNotIn('turns',y)
    with self.assertRaises(urllib.error.HTTPError):call('profile',{'profile_id':'missing','task':'','context_revision':1})
    self.assertEqual(call('state',{'conversation':'other'})['snapshot']['context_profile']['id'],'writer')
   finally:server.shutdown()

if __name__=='__main__':unittest.main()
