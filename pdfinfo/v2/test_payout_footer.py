import unittest
from payout_footer import parse_footer
H="Example 2026\nSINGLES MAIN DRAW\n"
class Test(unittest.TestCase):
    def test_main(self):
        r=parse_footer(H+"Quarterfinals   Semifinals   Final  Winner\n€1,000 10 pt € 2,000 20 pt €3,000 30 pt €4,000 40 pt","MDS",2026)
        self.assertEqual(r["status"],"read")
        self.assertEqual(r["rows"][3]["stage"],"W")
        self.assertEqual(r["rows"][3]["amount"],"4000")
    def test_qual(self):
        r=parse_footer("Example 2026\nSINGLES QUALIFYING DRAW\nQ1 Q2 Qualifier\n€100 1 pt €200 2 pt €0 3 pt","QS",2026)
        self.assertEqual(r["rows"][2]["stage"],"Q_PASS")
        self.assertEqual(r["rows"][2]["amount"],"0")
    def test_no_guess(self):
        self.assertEqual(parse_footer(H+"Final Winner\n€100 1 pt","MDS",2026)["status"],"footer_not_recognized")
        self.assertEqual(parse_footer(H+"Final Winner\n€100 1 pt €200 2 pt","QS",2026)["status"],"heading_unverified")
    def test_dollars(self):
        r=parse_footer(H+"Final Winner\n$100 1 pt $200 2 pt","MDS",2026)
        self.assertIsNone(r["rows"][0]["currency"])
    def test_doubles_scope(self):
        r=parse_footer("Example 2026\nDOUBLES MAIN DRAW\nFinal Winner\n€100 1 pt €200 2 pt","MDD",2026)
        self.assertEqual(r["rows"][0]["prize_scope"],"doubles_draw_unit_unverified")
    def test_conflict(self):
        p=H+"Final Winner\n€100 1 pt €200 2 pt"
        self.assertEqual(parse_footer(p+"\f"+H+"Final Winner\n€110 1 pt €200 2 pt","MDS",2026)["status"],"footer_conflict")
if __name__=="__main__":unittest.main()
