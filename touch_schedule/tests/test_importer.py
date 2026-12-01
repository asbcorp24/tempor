import unittest
from pathlib import Path
from importer import parse_workbook

class ExcelImportTests(unittest.TestCase):
    def test_uploaded_sample(self):
        path=Path(__file__).resolve().parents[2]/"Расписание групп 30.11.xls"
        if not path.exists():
            self.skipTest("Example workbook is not stored in the GitHub repository")
        data=parse_workbook(path.read_bytes())
        self.assertEqual(data["start"],"2026-11-30")
        self.assertEqual(data["end"],"2026-12-05")
        self.assertIn("101",data["groups"])
        monday=data["groups"]["101"]["0"]
        third=next(x for x in monday if x["number"]==3)
        self.assertEqual(len(third["slots"]),2)
        self.assertEqual([x["room"] for x in third["slots"]],["319","104"])

if __name__=="__main__":
    unittest.main()
