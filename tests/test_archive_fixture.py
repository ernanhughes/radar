"""Post-run fixture checks; do not alter the original ranking protocol."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from experiments.cr02 import file_state, load, message, run, summarize


class ArchiveFixtureTests(unittest.TestCase):
    def test_load_filters_and_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.sqlite'
            con = sqlite3.connect(path)
            con.executescript('''
                CREATE TABLE threads(id INTEGER PRIMARY KEY, updated_at_ms INTEGER);
                CREATE TABLE items(id INTEGER PRIMARY KEY,thread_id INTEGER,created_at_ms INTEGER,
                    role TEXT,kind TEXT,text TEXT,content_hash TEXT,redaction_count INTEGER);
                CREATE TABLE item_revisions(item_id INTEGER);
                INSERT INTO threads VALUES (1,100),(2,200);
                INSERT INTO items VALUES
                  (1,1,90,'user','message','RADAR-01 approved','a',0),
                  (2,1,90,'user','message','redacted','b',1),
                  (3,1,90,'user','message','revised','c',0),
                  (4,1,110,'user','message','bad time','d',0),
                  (5,1,80,'assistant','reasoning','not a message','e',0),
                  (6,2,190,'assistant','final_answer','completed','f',0),
                  (7,2,190,'assistant','final_answer','','g',0),
                  (8,2,190,'assistant','final_answer',NULL,'h',0);
                INSERT INTO item_revisions VALUES(3);
            ''')
            con.commit(); con.close()
            rows, state = load(path)
            self.assertEqual([x.id for x in rows], [1,6])
            self.assertEqual(state, file_state(path))
            Path(str(path)+'-wal').touch()
            with self.assertRaises(RuntimeError):
                load(path)

    def test_zero_opportunity_and_repeat(self):
        q = message((1,1,100,101,'user','1','Implement RADAR-02 and verify the resulting evidence'))
        candidate = message((2,2,50,55,'assistant','2','Different task'))
        rows, _ = run([q,candidate])
        self.assertEqual(rows,run([q,candidate])[0])
        result=summarize(rows)
        self.assertEqual(result['opportunity_queries'],0)
        self.assertIsNone(result['methods']['lexical']['hit_rate_positive_queries'])
        self.assertEqual(result['methods']['lexical']['zero_result_queries'],1)

if __name__ == '__main__': unittest.main()
