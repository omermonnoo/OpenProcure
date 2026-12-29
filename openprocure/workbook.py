"""Validated workbook import and export; no formula evaluation or macros."""
from datetime import date, datetime, timedelta
from io import BytesIO
from math import isfinite
from zipfile import ZipFile, BadZipFile
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from .planning import Item, Demand, Receipt

HEADERS = {
    "Items": ["sku","name","supplier","unit","on_hand","lead_days","review_days","service_level","minimum_order","lot_size"],
    "Demand": ["sku","date","quantity"],
    "Receipts": ["sku","date","quantity"],
}
MAX_BYTES = 5_000_000
MAX_ROWS = 50_000

def text(value):
    return str(value).strip() if value is not None else ""

def number(value):
    if isinstance(value,bool) or value is None:
        raise ValueError("Expected a number")
    n=float(value)
    if not isfinite(n):
        raise ValueError("Expected a finite number")
    return n

def integer(value):
    n=number(value)
    if n != int(n):
        raise ValueError("Expected an integer")
    return int(n)

def datum(value):
    if isinstance(value,datetime): return value.date()
    if isinstance(value,date): return value
    return date.fromisoformat(str(value))

def load(data):
    if len(data)>MAX_BYTES: raise ValueError("Workbook exceeds 5 MB")
    try:
        with ZipFile(BytesIO(data)) as z:
            if len(z.infolist())>1000 or sum(i.file_size for i in z.infolist())>40_000_000:
                raise ValueError("Expanded workbook exceeds size limit")
        book=load_workbook(BytesIO(data),read_only=True,data_only=False,keep_links=False)
    except Exception as e:
        raise ValueError(f"Invalid .xlsx workbook: {e}") from e
    parsed={}
    try:
        for name, expected in HEADERS.items():
            if name not in book.sheetnames: raise ValueError(f"Missing worksheet: {name}")
            ws=book[name]
            # Iterate only required columns even for oversized sheet dimensions.
            rows=ws.iter_rows(max_col=len(expected),values_only=False)
            header=next(rows,None)
            if header is None or [text(c.value) for c in header]!=expected:
                raise ValueError(f"{name}: expected headers {', '.join(expected)}")
            parsed[name]=[]
            for row_no,row in enumerate(rows,2):
                if row_no>MAX_ROWS+1: raise ValueError(f"{name}: too many rows")
                if all(c.value is None for c in row): continue
                if any(c.data_type=='f' for c in row): raise ValueError(f"{name} row {row_no}: formulas are not allowed")
                v=[c.value for c in row]
                try:
                    if name=="Items":
                        parsed[name].append(Item(*map(text,v[:4]),number(v[4]),integer(v[5]),integer(v[6]),number(v[7]),number(v[8]),number(v[9])))
                    else:
                        cls=Demand if name=="Demand" else Receipt
                        parsed[name].append(cls(text(v[0]),datum(v[1]),number(v[2])))
                except (ValueError,TypeError,OverflowError) as exc:
                    raise ValueError(f"{name} row {row_no}: {exc}") from exc
    finally:
        book.close()
    return parsed["Items"],parsed["Demand"],parsed["Receipts"]

def sample(today):
    """Synthetic manufacturing data, never actual business records."""
    items=[
        Item("LAT-01","SBR latex","Demo supplier A","kg",26000,60,14,.95,10000,1000),
        Item("JUT-01","Jute backing","Demo supplier B","kg",10500,18,14,.95,5000,500),
        Item("PE-01","Polyethylene resin","Demo supplier C","kg",18000,20,14,.90,2000,500),
        Item("PKG-01","Packaging roll","Demo supplier D","roll",450,8,7,.95,100,25),
    ]
    demand=[]
    for idx,item in enumerate(items):
        base=[1350,280,180,24][idx]
        for i in range(60):
            day=today-timedelta(days=60-i)
            qty=round(base*(.68+((i*7+idx*3)%11)*.065),1)
            demand.append(Demand(item.sku,day,qty))
    receipts=[Receipt("LAT-01",today+timedelta(days=12),18000),
              Receipt("JUT-01",today+timedelta(days=10),5000)]
    return items,demand,receipts

def sample_xlsx(today):
    book=Workbook()
    book.remove(book.active)
    items,demand,receipts=sample(today)
    rows={"Items":[list(i.__dict__.values()) for i in items],
          "Demand":[[d.sku,d.day,d.quantity] for d in demand],
          "Receipts":[[r.sku,r.day,r.quantity] for r in receipts]}
    for name,header in HEADERS.items():
        ws=book.create_sheet(name)
        ws.append(header)
        for cell in ws[1]:
            cell.font=Font(color="FFFFFF",bold=True)
            cell.fill=PatternFill("solid",fgColor="153C42")
        for row in rows[name]: ws.append(row)
        ws.freeze_panes="A2"
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width=max(14,min(30,max(len(str(c.value)) for c in col)+2))
    out=BytesIO()
    book.save(out)
    return out.getvalue()
