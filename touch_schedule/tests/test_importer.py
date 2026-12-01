import io
import unittest
from datetime import date
from pathlib import Path
from openpyxl import Workbook
from importer import parse_workbook

class ExcelImportTests(unittest.TestCase):
    def test_structure_and_subgroups(self):
        w=Workbook()
        s=w.active
        s.title="Текущее расписание"
        s["A2"]="30.11.2026-05.12.2026"
        s["A9"]="101";s["B9"]=1;s["C9"]="8.00-9.30";s["E9"]="Физика";s["H9"]="111";s["E10"]="Иванов И.И."
        s["B11"]=2;s["C11"]="9.40-11.10";s["E11"]="Родной язык";s["F11"]="319";s["G11"]="Информатика";s["H11"]="308"
        s["E12"]="Иванов И.И.";s["G12"]="Петров П.П."
        b=io.BytesIO()
        w.save(b)
        out=parse_workbook(b.getvalue())
        self.assertEqual(out["start"],"2026-11-30")
        self.assertEqual(out["end"],"2026-12-05")
        mon=out["groups"]["101"]["0"]
        self.assertEqual(mon[0]["slots"][0]["room"],"111")
        self.assertEqual([v["room"] for v in mon[1]["slots"]],["319","308"])

    def test_real_uploaded_sample_if_present(self):
        p=Path(__file__).resolve().parents[2]/"Расписание групп 30.11.xls"
        if not p.exists():
            self.skipTest("User's example workbook is not committed to GitHub")
        result=parse_workbook(p.read_bytes())
        self.assertEqual(result["start"],"2026-11-30")
        self.assertIn("101",result["groups"])
        pair=next(v for v in result["groups"]["101"]["0"] if v["number"]==3)
        self.assertEqual([x["room"] for x in pair["slots"]],["319","104"])

if __name__=="__main__":
    unittest.main()
