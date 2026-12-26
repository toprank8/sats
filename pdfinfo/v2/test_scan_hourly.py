from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import unittest
import json
from scan_hourly import run


class HourlyTest(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.cal=self.root/"cal.csv"; self.cal.write_text("circuit,year,tournament_id\nATP,2026,311\n")
        self.ref=self.root/"ref.json";self.ref.write_text(json.dumps([{"circuit":"ATP","year":2026,"expected":1,"basis":"completed_calendar"}]))
        self.inp=self.root/"input"
        self.ob=self.root/"obs.json";self.ob.write_text("[]")
        self.out=self.root/"audit.json"; self.state=self.root/"state.json"

    def tearDown(self):
        self.temp.cleanup()

    def scan(self,circuits={"ATP"}):
        return run(self.cal,self.ref,self.inp,self.root/"archive",self.ob,self.out,self.state,circuits)

    def test_no_calendar(self):
        self.assertEqual(self.scan({"WTA"})["result"],"calendar_missing")
        self.assertFalse(self.state.exists())

    def test_first_and_unchanged(self):
        self.assertEqual(self.scan()["result"],"audited")
        with patch("scan_hourly.audit",side_effect=AssertionError("must not reparse")):
            self.assertEqual(self.scan()["result"],"unchanged")

    def test_new_and_changed_file(self):
        self.scan()
        p=self.inp/"ATP"/"2026"/"311"/"QD.pdf"
        p.parent.mkdir(parents=True)
        p.write_bytes(b"not PDF")
        self.assertEqual(self.scan()["result"],"audited")
        self.assertEqual(self.scan()["result"],"unchanged")
        p.write_bytes(b"different document")
        self.assertEqual(self.scan()["result"],"audited")
        p.unlink()
        self.assertEqual(self.scan()["result"],"audited")

    def test_missing_output_recreated(self):
        self.scan(); self.out.unlink()
        self.assertEqual(self.scan()["result"],"audited")

    def test_receipt_change(self):
        self.scan()
        self.ob.write_text(json.dumps([{"circuit":"ATP","year":2026,"tournament_id":"311","draw":"QD","http_status":403}]))
        self.assertEqual(self.scan()["result"],"audited")
        report=json.loads(self.out.read_text())
        self.assertEqual(report["summary"][0]["status_counts"]["access_blocked"],1)

    def test_no_skip_on_read_error(self):
        r={"documents":[{"status":"read_error"}],"summary":[]}
        with patch("scan_hourly.audit",return_value=r) as a:
            self.assertTrue(self.scan()["retry_needed"])
            self.assertTrue(self.scan()["retry_needed"])
            self.assertEqual(a.call_count,2)


if __name__=="__main__": unittest.main()
