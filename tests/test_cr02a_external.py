import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from experiments import cr02a_external as e

class ExternalTests(unittest.TestCase):
    def test_digest_binds_read_once_and_projects_only_approved_fields(self):
        rows=[{'finding_id':str(i),'query':'invented query','prior':'','finding':'invented evidence','human_label':'NEVER_INCLUDE','source_id':'NEVER_INCLUDE'} for i in range(25)]
        raw=json.dumps(rows).encode();h=hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.json';p.write_bytes(raw)
            with patch.object(e,'PACKAGE',h):
                out=e.load_sample(p,h);self.assertEqual(len(out),25);self.assertNotIn('NEVER_INCLUDE',out[0][1]);self.assertIn('invented evidence',out[0][1])
                with self.assertRaises(e.op.Blocked):e.load_sample(p,'incorrect')
                p.write_bytes(raw+b' ')
                with self.assertRaises(e.op.Blocked):e.load_sample(p,h)
    def test_credential_pattern_blocks(self):
        self.assertTrue(e.SECRET.search('sk-'+'A'*25));self.assertTrue(e.SECRET.search('password='+'A'*25))
    def test_no_inherited_configuration(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(e.os.environ,{'OPENCODE_API_KEY':'fake-synthetic','UNRELATED_API_KEY':'ignored','OPENCODE_CONFIG':'ignored'},clear=True):
            env=e.isolated_env(Path(d));self.assertNotIn('UNRELATED_API_KEY',env);self.assertNotIn('OPENCODE_CONFIG',env);self.assertEqual(env['OPENCODE_PURE'],'1');self.assertEqual(env['OPENCODE_PERMISSION'],'{"*": "deny"}')

if __name__=='__main__':unittest.main()
