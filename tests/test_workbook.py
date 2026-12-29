from datetime import date
from io import BytesIO
import unittest
from openpyxl import load_workbook
from openprocure.workbook import sample,sample_xlsx,load
from openprocure.planning import plan_all

class WorkbookTests(unittest.TestCase):
    def test_roundtrip(self):
        today=date(2026,1,1)
        data=load(sample_xlsx(today))
        self.assertEqual(data,sample(today))
        self.assertEqual(len(plan_all(*data,today)),4)
    def test_bad_zip(self):
        with self.assertRaises(ValueError): load(b"bad")
    def test_reject_formula(self):
        book=load_workbook(BytesIO(sample_xlsx(date(2026,1,1))))
        book["Items"]["E2"]="=1+2"
        stream=BytesIO();book.save(stream)
        with self.assertRaisesRegex(ValueError,"formulas"): load(stream.getvalue())
    def test_missing_sheet(self):
        book=load_workbook(BytesIO(sample_xlsx(date(2026,1,1))))
        del book["Receipts"]
        stream=BytesIO();book.save(stream)
        with self.assertRaisesRegex(ValueError,"Missing worksheet"): load(stream.getvalue())
