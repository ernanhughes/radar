import hashlib,json,sqlite3,tempfile,threading,time,unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from radar_app.discovery import discover,revalidate
from radar_app.state import Session
from experiments import cr02a as cr

def fixture(path):
 c=sqlite3.connect(path);c.executescript('''CREATE TABLE threads(id INTEGER PRIMARY KEY,provider_id TEXT,external_id TEXT,updated_at_ms INTEGER,source_id INTEGER,first_ingested_at TEXT,last_ingested_at TEXT);
 CREATE TABLE sources(id INTEGER PRIMARY KEY,identity TEXT); CREATE TABLE source_snapshots(id INTEGER PRIMARY KEY,source_id INTEGER,taken_at TEXT);
 CREATE TABLE items(id INTEGER PRIMARY KEY,thread_id INTEGER,turn_id INTEGER,turn_external_id TEXT,external_id TEXT,role TEXT,kind TEXT,item_type TEXT,text TEXT,raw_json TEXT,content_hash TEXT,redaction_count INTEGER,created_at_ms INTEGER,ingested_at TEXT,source_snapshot_id INTEGER,rollout_ordinal INTEGER);
 CREATE TABLE item_revisions(item_id INTEGER); INSERT INTO sources VALUES(1,'source'); INSERT INTO source_snapshots VALUES(1,1,'2020-01-01T00:00:00Z');''')
 for i,text in enumerate(['Project radar lexical retrieval was previously rejected','Project radar lexical retrieval was previously rejected','Project radar lexical retrieval prototype','Project radar implementation evidence in another project','Project radar private flagged evidence'],1):
  c.execute('INSERT INTO threads VALUES(?,?,?,?,?,?,?)',(i,'fixture',f'thread{i}',30,1,'2020-01-01T00:00:00Z','2020-01-01T00:00:00Z'))
  raw=json.dumps({'text':text});c.execute('INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(i,i,1,'turn',f'item{i}','user','message','message',text,raw,cr.digest(raw),1 if i==5 else 0,20,'2020-01-01T00:00:00Z',1,0))
 c.commit();c.close()

class PrototypeTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'archive.sqlite';fixture(self.path);self.pool=ThreadPoolExecutor(1);self.s=Session(self.path,Path(self.tmp.name)/'feedback.jsonl',self.pool)
 def tearDown(self):self.s.cancel.set();self.pool.shutdown();self.tmp.cleanup()
 def ready(self):
  self.s.turn('Project radar lexical retrieval prototype', 'user',True)
  for _ in range(100):
   x=self.s.view()
   if x['snapshot']['status']!='searching':return x
   time.sleep(.02)
  self.fail('search never finished')
 def test_retrieval_integrity_duplicate_exclusion_and_source_revision(self):
  f,c=discover(self.path,'Project radar lexical retrieval prototype',threading.Event());self.assertEqual(len(f),2);self.assertEqual(len({x['evidence'] for x in f}),2)
  for x in f:
   p=x['passage'];self.assertEqual(x['evidence'][p['start']:p['end']],p['text']);self.assertTrue(revalidate(self.path,x));self.assertIsNone(x['measurements']['confidence'])
  db=sqlite3.connect(self.path);db.execute('update items set text=? where id=?',('changed',f[0]['source']['archive_row']));db.commit();db.close();self.assertFalse(revalidate(self.path,f[0]))
 def test_zero_artifact_and_explicit_attachment(self):
  x=self.ready();self.assertEqual(x['snapshot']['status'],'ready');self.assertEqual(x['artifact_ref']['artifact_kind'],'radar.evidence.snapshot');fid=x['snapshot']['findings'][0]['id'];self.assertFalse(x['attachments']);self.s.action(1,x['artifact_ref']['artifact_id'],fid,'inspect');x=self.s.view();self.assertFalse(x['attachments']);self.s.action(1,x['artifact_ref']['artifact_id'],fid,'attach');x=self.s.view();self.assertEqual(len(x['attachments']),1);self.s.action(1,x['artifact_ref']['artifact_id'],fid,'remove');x=self.s.view();self.assertFalse(x['attachments']);self.s.action(1,x['artifact_ref']['artifact_id'],fid,'attach');x=self.s.view();self.s.turn('follow-up','user',False);y=self.s.view();self.assertEqual(y['snapshot']['status'],'disabled');self.assertEqual(len(y['turns'][-1]['context']),1);self.assertFalse(y['attachments']);self.assertTrue(any(json.loads(l)['action']=='incorporated' for l in self.s.feedback.read_text().splitlines()))
  with self.assertRaises(ValueError):self.s.action(1,x['artifact_ref']['artifact_id'],fid,'attach')
 def test_late_results_not_applied_and_sessions_isolate(self):
  self.s.turn('Project radar lexical retrieval prototype','user',True);self.s.turn('other','user',False);time.sleep(.1);self.assertEqual(self.s.view()['snapshot']['status'],'disabled');self.assertFalse(self.s.view()['snapshot']['findings']);other=Session(self.path,self.s.feedback,self.pool);self.assertFalse(other.view()['turns']);self.assertNotEqual(other.id,self.s.id)

if __name__=='__main__':unittest.main()
