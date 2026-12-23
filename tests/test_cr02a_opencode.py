import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from experiments import cr02a_opencode as op

class OpenCodeTests(unittest.TestCase):
    def row(self):return {'id':op.MODEL,'provider':op.PROVIDER,'model':op.MODEL_ID,'free':True,'price_usd_per_million':0,'metadata_source':'opencode:model.list'}
    def label(self):return {**{k:'unable' for k in op.cal.a.QUESTIONS},'category':'unclassified','notes':'Insufficient context'}
    def fixture(self):
        text=json.dumps(self.label());events=[{'type':'text','sessionID':'ses_abc','part':{'text':text}}];export={'info':{'id':'ses_abc','cost':0},'messages':[{'type':'assistant','id':'msg_a','model':{'providerID':op.PROVIDER,'id':op.MODEL_ID},'finish':'stop','cost':0,'content':[{'type':'text','text':text}],'tokens':{'input':42,'output':50}}]};return events,export
    def test_exact_zero_price_required(self):
        d={'models':[self.row()]};self.assertEqual(op.check_worker_price(d)['id'],op.MODEL)
        for value in (None,False,0.001):
            d={'models':[dict(self.row(),price_usd_per_million=value)]}
            with self.assertRaises(op.Blocked):op.check_worker_price(d)
        with self.assertRaises(op.Blocked):op.check_worker_price({'models':[dict(self.row(),id='opencode/'+op.MODEL_ID)]})
    def test_every_price_band_must_be_zero(self):
        band={'input':0,'output':0,'cache':{'read':0,'write':0}};row={'providerID':op.PROVIDER,'id':op.MODEL_ID,'cost':[band]};op.check_cli_price(op.MODEL,{'data':[row]})
        with self.assertRaises(op.Blocked):op.check_cli_price(op.MODEL,{'data':[dict(row,cost=[band,dict(band,output=1)])]})
    def test_session_identity_cost_and_tool_guard(self):
        e,x=self.fixture();label,receipt=op.validate_session(e,x);self.assertEqual(receipt['reported_cost_usd'],0);self.assertEqual(label,self.label())
        for bad in (None,0.01):
            e,x=self.fixture();x['messages'][0]['cost']=bad
            with self.assertRaises(op.Blocked):op.validate_session(e,x)
        e,x=self.fixture();x['messages'][0]['model']['providerID']='opencode'
        with self.assertRaises(op.Blocked):op.validate_session(e,x)
        e,x=self.fixture();e.append({'type':'tool_use','sessionID':'ses_abc'})
        with self.assertRaises(op.Blocked):op.validate_session(e,x)
    def test_authorization_and_unknown_price_block_before_private_read(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'calibration-v2').mkdir()
            with patch.object(op,'execute') as execute,patch.object(op,'worker_discovery',return_value={'models':[dict(self.row(),free=None,price_usd_per_million=None)]}):
                self.assertEqual(op.assess(root,None),2);self.assertEqual(op.qualify(root),2);execute.assert_not_called()
    def test_probe_requires_uncertainty(self):
        label=self.label();op.verify_probe('uncertainty',label)
        label.update(relationship='yes',worth_inspecting='yes')
        with self.assertRaises(op.Blocked):op.verify_probe('uncertainty',label)
    def test_published_offer_only_accepts_missing_not_conflicting_prices(self):
        row=dict(self.row(),free=None,price_usd_per_million=None,metadata_source='unknown')
        with patch.object(op,'offer_receipt',return_value={'advertised_price_usd':0}):
            self.assertEqual(op.synthetic_worker_price({'models':[row]},True)['worker_price'],'unknown')
            for bad in (dict(row,free=False),dict(row,price_usd_per_million=.1),dict(row,model='other')):
                with self.assertRaises(op.Blocked):op.synthetic_worker_price({'models':[bad]},True)
            op.synthetic_cli_price(op.MODEL,{'data':[]},True)
            with self.assertRaises(op.Blocked):op.synthetic_cli_price('other',{'data':[]},True)
            with self.assertRaises(op.Blocked):op.synthetic_cli_price(op.MODEL,{'data':[{'providerID':op.PROVIDER,'id':op.MODEL_ID,'cost':[{'input':.1}]}]},True)
    def test_offer_does_not_allow_historical_input(self):
        with patch.object(op,'worker_discovery') as discovery:
            with self.assertRaises(op.Blocked):op.execute({'query':'private hypothetical'},use_offer=True)
            discovery.assert_not_called()

if __name__=='__main__':unittest.main()
