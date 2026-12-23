import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from experiments import cr02a as a


def m(i,t,ts,end,text,role='user'):
    return a.Record(i,t,ts,end,role,text,a.words(text),a.masked_words(text),a.identifiers(text),a.normalized_hash(text),bool(a.MARKER.search(text)),{})


class RetrievalTests(unittest.TestCase):
    def test_mask_and_exact_id_abstain(self):
        q=m(1,1,100,101,'RADAR-CR-02 useful evidence')
        matched=m(2,2,10,11,'RADAR-CR-02 unrelated')
        semantic=m(3,3,12,13,'useful evidence')
        ranks,_=a.rank(q,[matched,semantic])
        self.assertEqual([x.id for x in ranks['exact_id']],[2])
        self.assertEqual([x.id for x in ranks['masked']],[3])
        self.assertFalse(a.rank(m(4,4,50,51,'no identifier here'),[matched])[0]['exact_id'])

    def test_cutoff_duplicate_and_budget(self):
        q=m(1,1,100,110,'Historical project decision approved')
        duplicate=m(2,2,50,60,'Historical project decision approved')
        good=m(3,3,70,80,'Historical project previous evidence')
        same=m(4,1,20,30,'Historical project')
        ongoing=m(5,5,40,100,'Historical project')
        future=m(6,6,101,110,'Historical project')
        pool=a.eligible(q,[q,duplicate,good,same,ongoing,future]);self.assertEqual({x.id for x in pool},{2,3})
        r,_=a.rank(q,pool)
        self.assertIn(duplicate,r['lexical']);self.assertNotIn(duplicate,r['duplicate_controlled'])
        self.assertTrue(all(len(x)<=5 for x in r.values()))
        self.assertEqual(r,a.rank(q,pool)[0])

    def test_stratified_thread_disjoint_split_without_ids(self):
        rows=[m(i+100,i+100,1,2,'other early evidence',role='assistant') for i in range(5)]
        rows += [m(i,i,100+i,101+i,'Investigate previous decisions and ' + 'ordinary text '*10) for i in range(1,51)]
        dev,held,pop=a.choose_queries(rows)
        self.assertEqual((len(dev),len(held)),(10,30))
        self.assertFalse({x.thread for x in dev}&{x.thread for x in held})
        self.assertTrue(all(not x.ids for x in dev+held))
        self.assertEqual((dev,held),a.choose_queries(rows)[:2])

    def test_exact_span_and_html_escaping(self):
        rec=m(1,1,10,11,'<script>alert(1)</script> & evidence')
        span=a.passage(rec,12)
        self.assertEqual(span['text'],rec.text[:12]);self.assertEqual(span['end'],12)
        self.assertNotIn('<script>',a.esc(rec.text))


class SourceResolutionTests(unittest.TestCase):
    def test_separate_connection_digest_and_source_change(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'fixture.sqlite'; con=sqlite3.connect(path)
            con.executescript('''CREATE TABLE threads(id INTEGER PRIMARY KEY,provider_id TEXT,external_id TEXT,updated_at_ms INTEGER,source_id INTEGER,first_ingested_at TEXT,last_ingested_at TEXT);
            CREATE TABLE sources(id INTEGER PRIMARY KEY,identity TEXT);
            CREATE TABLE source_snapshots(id INTEGER PRIMARY KEY,source_id INTEGER,taken_at TEXT);
            CREATE TABLE items(id INTEGER PRIMARY KEY,thread_id INTEGER,turn_id INTEGER,turn_external_id TEXT,external_id TEXT,role TEXT,kind TEXT,item_type TEXT,text TEXT,raw_json TEXT,content_hash TEXT,redaction_count INTEGER,created_at_ms INTEGER,ingested_at TEXT,source_snapshot_id INTEGER,rollout_ordinal INTEGER);
            CREATE TABLE item_revisions(item_id INTEGER);
            INSERT INTO threads VALUES(1,'fixture','thread',30,1,'2020-01-01T00:00:00Z','2020-01-01T00:00:00Z');
            INSERT INTO sources VALUES(1,'source'); INSERT INTO source_snapshots VALUES(1,1,'2020-01-01T00:00:00Z');''')
            raw='{"example":true}'; con.execute('INSERT INTO items VALUES(1,1,1,?,?,?,?,?,?,?,?,?,?,?,?,?)',('t','i','user','message','message','hello world',raw,a.digest(raw),0,20,'2020-01-01T00:00:00Z',1,0));con.commit();con.close()
            rows, counts, _=a.load(path);self.assertEqual(len(rows),1);self.assertEqual(counts['fixture']['eligible'],1)
            con=a.connect(path)
            try:
                self.assertTrue(a.source_check(con,rows[0],a.passage(rows[0])))
                with self.assertRaises(ValueError): a.source_check(con,rows[0],{'start':0,'end':3,'text':'bad'})
            finally:con.close()
            con=sqlite3.connect(path);con.execute("UPDATE items SET text='different' WHERE id=1");con.commit();con.close()
            con=a.connect(path)
            try:
                with self.assertRaises(ValueError):a.source_check(con,rows[0],a.passage(rows[0]))
            finally:con.close()

if __name__=='__main__':unittest.main()
