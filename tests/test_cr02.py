import unittest
from experiments.cr02 import message, select_queries, eligible, rank, summarize, run


def m(i, t, ts, updated, text, role='user', digest=None):
    return message((i,t,ts,updated,role,digest or str(i),text))


class ProtocolTests(unittest.TestCase):
    def test_strict_cutoff_and_cross_thread(self):
        q=m(1,1,100,120,'Implement RADAR-02 and verify the resulting evidence')
        good=m(2,2,80,90,'RADAR-02 approved')
        future=m(3,3,101,110,'RADAR-02 rejected')
        ongoing=m(4,4,50,100,'RADAR-02 blocked')
        same=m(5,1,60,90,'RADAR-02 decided')
        duplicate=m(6,5,85,90,'RADAR-02 approved',digest=good.digest)
        self.assertEqual([x.id for x in eligible(q,[q,good,future,ongoing,same,duplicate])],[6])

    def test_query_selection_no_positive_condition(self):
        a=m(1,1,100,121,'Implement RADAR-02 and verify the resulting evidence')
        b=m(2,2,200,220,'Implement ALPHA-99 and verify the resulting evidence')
        c=m(3,1,110,121,'Implement RADAR-03 and verify the resulting evidence')
        qs,n=select_queries([a,b,c])
        self.assertEqual(n,2)
        self.assertEqual({q.id for q in qs},{1,2})

    def test_abstain_and_fixed_slot_metric(self):
        a=m(1,1,100,105,'Implement RADAR-02 and verify the resulting evidence')
        b=m(2,2,50,55,'RADAR-02 approved',role='assistant')
        c=m(3,3,60,65,'unrelated',role='assistant')
        r,p=run([a,b,c]); s=summarize(r)
        self.assertEqual(s['methods']['lexical']['precision_at_5_fixed_slots'],.2)
        self.assertEqual(s['methods']['lexical']['unfilled_slots'],4)
        self.assertEqual(s['methods']['lexical']['hit_rate_positive_queries'],1)

if __name__ == '__main__': unittest.main()
