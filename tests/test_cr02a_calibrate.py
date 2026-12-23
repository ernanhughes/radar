import unittest
from experiments import cr02a_calibrate as c


class CalibrationTests(unittest.TestCase):
    def test_selection_reproducible_and_stratified(self):
        items=[dict(finding_id=f'D01-F{i:02}',similarity=1 if i<9 else i/100,near=i<9,conflict=9<=i<15,decision=15<=i<20) for i in range(50)]
        first=c.select(items);self.assertEqual(first,c.select(list(reversed(items))))
        self.assertEqual(len(first),25);self.assertEqual(len({x['finding_id'] for x in first}),25)
        self.assertTrue(all(not x['near'] for x in first if x['stratum']=='strong_lexical_proxy'))
    def test_label_validation_and_composite(self):
        l={k:'yes' for k in c.a.QUESTIONS};l.update(redundant='no',misleading='no',insufficient='no',category='forgotten_decision',notes='Earlier rejection bears on next decision')
        self.assertEqual(c.validate_label(l),l);self.assertTrue(c.useful(l))
        l['adds_information']='uncertain';self.assertFalse(c.useful(l))
        l['notes']=''
        with self.assertRaises(ValueError):c.validate_label(l)
        l['relationship']='unable';l['category']='unclassified';self.assertEqual(c.validate_label(l),l)
    def test_reject_invalid_or_extra_fields(self):
        with self.assertRaises(ValueError):c.validate_label({'relationship':'yes'})
        l={k:'unable' for k in c.a.QUESTIONS};l.update(category='unclassified',notes='',extra='not a field')
        with self.assertRaises(ValueError):c.validate_label(l)

if __name__=='__main__':unittest.main()
