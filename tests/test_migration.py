import unittest
import tempfile
import json
from pathlib import Path
from lakebridge.migration import connect,load_snapshot,apply_changes,validate,target_rows

class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=connect(Path(self.tmp.name)/"target.db")
        snapshot=json.loads(Path("data/legacy.json").read_text())
        self.assertTrue(load_snapshot(self.db,snapshot["records"]))
        self.events=[json.loads(x) for x in Path("data/changes.jsonl").read_text().splitlines()]
        self.current=json.loads(Path("data/current.json").read_text())
    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()
    def test_incremental_and_replay(self):
        self.assertEqual(apply_changes(self.db,self.events)["applied"],3)
        self.assertEqual(apply_changes(self.db,self.events)["replayed"],3)
        self.assertTrue(validate(self.db,self.current)["cutover_ready_for_demo"])
        self.assertEqual([x["id"] for x in target_rows(self.db)],[1,3])
    def test_gap_rolls_back_batch(self):
        with self.assertRaises(ValueError):
            apply_changes(self.db,[self.events[0],self.events[2]])
        self.assertEqual([r["name"] for r in target_rows(self.db)],["Synthetic One","Synthetic Two"])
        self.assertEqual(apply_changes(self.db,self.events)["applied"],3)
    def test_conflicting_replay(self):
        apply_changes(self.db,self.events)
        with self.assertRaises(ValueError):
            apply_changes(self.db,[{"sequence":1,"op":"delete","customer_no":1}])
    def test_mismatch_detected(self):
        result=validate(self.db,self.current)
        self.assertFalse(result["cutover_ready_for_demo"])
        self.assertEqual(result["mismatched_ids"],[1,2,3])
    def test_snapshot_mismatch(self):
        with self.assertRaises(ValueError):
            load_snapshot(self.db,self.current)
if __name__=="__main__":
    unittest.main()
