import unittest
from reconcile_calendar import run,inventory
def row(i,name,category,site="NULL",other="NULL",year=2026):
    p=["NULL"]*22;p[0]=str(i);p[1]=name;p[3]=f"{year}-01-01 00:00:00";p[12]=site;p[17]=category;p[19]=other;return p
def official(c,id,cat):
    return {"circuit":c,"year":"2026","tournament_id":id,"category":cat,"calendar_url":"https://example.invalid/calendar","calendar_status":"completed","slug":"event"}
class Test(unittest.TestCase):
    def test_exact(self):
        r=run({"tours_wta":[row(7,"example","WTA 250","123")]},[official("WTA","123","WTA 250")],2026)
        self.assertEqual(len(r["links"]),1);self.assertEqual(r["inventory"][0]["draws"]["QD"],"unknown")
    def test_conflict(self):
        r=run({"tours_wta":[row(7,"example","WTA 250","123")]},[official("WTA","123","WTA 500")],2026)
        self.assertEqual(len(r["conflicts"]),1);self.assertFalse(r["links"])
    def test_candidate_duplicate(self):
        r=run({"tours_atp":[row(7,"a","ATP 250","123"),row(8,"b","Challenger 75","123")]},[official("ATP","123","ATP 250")],2026)
        self.assertEqual(len(r["conflicts"]),1)
    def test_itf(self):
        r=run({"tours_atp":[row(7,"a","Future",other="1100000000"),row(8,"b","Future")]},[],2026)
        self.assertEqual(r["summary"],{"ITF_M:candidate":1,"ITF_M:missing_candidate":1})
        self.assertFalse(r["links"])
    def test_mismatch_year(self):
        r=run({"tours_wta":[row(7,"example","WTA 250","123",year=2025)]},[official("WTA","123","WTA 250")],2026)
        self.assertEqual(len(r["unmatched_calendar"]),1)
    def test_finals_alias(self):
        r=run({"tours_wta":[row(7,"finals","Championships","123")]},[official("WTA","123","Finals")],2026)
        self.assertEqual(len(r["links"]),1)
if __name__=="__main__":unittest.main()
