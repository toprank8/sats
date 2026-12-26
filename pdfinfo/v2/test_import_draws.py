import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import csv
from import_draws import DRAWS, slots, parse_layout, audit

def make_row(c="WTA",tid="2012",**kw):
    return dict(circuit=c,year="2026",tournament_id=tid,**kw)

def layout(draw="SINGLES MAIN DRAW",left="",right="",extra=""):
    return "Demo Open 2026\n"+draw+"\n"+" "*25+"Withdrawals"+" "*12+"Retirements\n"+" "*25+left.ljust(23)+right+"\n"+extra

class ReaderTest(unittest.TestCase):
    def test_four_draws_and_case(self):
        for c in ("ATP","CHALLENGER","WTA","WTA125"):
            x=list(slots([make_row(c)]))
            self.assertEqual(tuple(d["draw"] for d in x),DRAWS)
            self.assertEqual(x[-1]["candidate_url"].split("/")[-1],"QD.pdf" if c.startswith("WTA") else "qd.pdf")
    def test_duplicate_tournament(self):
        with self.assertRaises(ValueError): list(slots([make_row(),make_row()]))
    def test_na_requires_evidence(self):
        with self.assertRaises(ValueError): list(slots([make_row(QD="no")]))
    def test_wta_literal(self):
        r=parse_layout(layout(left="A. Demo Back spasms",right="B. Demo Neck Injury"),"MDS",2026)
        self.assertEqual(r["status"],"read")
        self.assertEqual([x["published_reason"] for x in r["incidents"]],["Back spasms","Neck Injury"])
    def test_qualifying_is_not_main(self):
        r=parse_layout(layout(draw="SINGLES QUALIFYING DRAW"),"MDS",2026)
        self.assertEqual(r["status"],"layout_review")
    def test_doubles(self):
        r=parse_layout(layout(draw="DOUBLES MAIN DRAW"),"MDD",2026)
        self.assertEqual(r["status"],"read")
        self.assertEqual(r["incident_count"],0)
    def test_qualifying_doubles(self):
        r=parse_layout(layout(draw="QUALIFYING DOUBLES",extra="Draw"),"QD",2026)
        self.assertEqual(r["status"],"read")
    def test_move_not_injury(self):
        r=parse_layout(layout(draw="SINGLES QUALIFYING DRAW",left="A. Demo Moved into Main",extra=" "*25+"Draw"),"QS",2026)
        self.assertEqual(r["incidents"][0]["published_reason"],"Moved into Main Draw")
    def test_no_reason_not_invented(self):
        r=parse_layout(layout(left="A. Demo"),"MDS",2026)
        self.assertIsNone(r["incidents"][0]["published_reason"])
    def test_atp_parenthetical(self):
        r=parse_layout(layout(left="Demo (Left thigh)"),"MDS",2026)
        self.assertEqual(r["incidents"][0]["published_reason"],"Left thigh")
    def test_alternates_not_included(self):
        r=parse_layout(layout(left="A. Demo Back spasms",extra=" "*25+"Alternates\n"+" "*25+"B. Demo"),"MDS",2026)
        self.assertEqual(len(r["incidents"]),1)
    def test_unrecognized_footer(self):
        self.assertEqual(parse_layout("Demo 2026 Singles Main Draw","MDS",2026)["status"],"layout_review")
    def test_multipage_partial_review(self):
        x=parse_layout(layout()+"\fSecond page", "MDS",2026)
        self.assertEqual(x["status"],"layout_review")
    def test_missing_404_not_na(self):
        with TemporaryDirectory() as d:
            ref=[dict(circuit="WTA",year=2026,expected=1,basis="completed_calendar")]
            obs=[dict(circuit="WTA",year=2026,tournament_id="2012",draw="QD",http_status=404)]
            result=audit([make_row()],ref,d,d,obs)
            row=result["summary"][0]
            self.assertEqual(row["candidate_draw_slots"],4)
            self.assertEqual(row["status_counts"],{"pending":3,"missing_404":1})
            self.assertFalse(row["season_documents_complete"])
    def test_not_applicable_only_with_evidence(self):
        with TemporaryDirectory() as d:
            r=make_row(**{k:"no" for k in DRAWS},**{k+"_evidence":"Official format notice" for k in DRAWS})
            ref=[dict(circuit="WTA",year=2026,expected=1,basis="completed_calendar")]
            result=audit([r],ref,d,d)
            self.assertTrue(result["summary"][0]["season_documents_complete"])
    def test_count_mismatch_not_complete(self):
        with TemporaryDirectory() as d:
            ref=[dict(circuit="WTA",year=2026,expected=2,basis="completed_calendar")]
            row=audit([make_row()],ref,d,d)["summary"][0]
            self.assertFalse(row["calendar_reconciled"])
    def test_official_calendar_counts(self):
        root=Path(__file__).parent
        with (root/"calendar_wta_2026.csv").open(newline="",encoding="utf-8") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(sum(r["circuit"]=="WTA" for r in rows),55)
        self.assertEqual(sum(r["circuit"]=="WTA125" for r in rows),67)
        self.assertEqual(len(list(slots(rows))),488)


if __name__=="__main__": unittest.main()
