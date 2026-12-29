"""Run a local-only HTTP dashboard with Python's standard library."""
import argparse
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from .planning import plan_all
from .workbook import load, sample, sample_xlsx, MAX_BYTES

HERE = Path(__file__).parent

class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, content_type, filename=None):
        self.send_response(status)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        if filename: self.send_header("Content-Disposition",f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def json(self,status,obj):
        self.send(status,json.dumps(obj,default=str,allow_nan=False).encode(),"application/json")

    def options(self):
        q=parse_qs(urlparse(self.path).query)
        return (date.fromisoformat(q.get("date",[date.today().isoformat()])[0]),
                int(q.get("window",["30"])[0]),int(q.get("horizon",["90"])[0]))

    def do_GET(self):
        path=urlparse(self.path).path
        static={"/":"index.html","/app.js":"app.js","/style.css":"style.css"}
        if path in static:
            content_type={"/":"text/html; charset=utf-8","/app.js":"text/javascript; charset=utf-8","/style.css":"text/css; charset=utf-8"}[path]
            self.send(200,(HERE/static[path]).read_bytes(),content_type)
            return
        try:
            today,window,horizon=self.options()
            if path=="/api/sample":
                self.json(200,plan_all(*sample(today),today,window,horizon))
            elif path=="/template.xlsx":
                self.send(200,sample_xlsx(today),"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","openprocure-template.xlsx")
            else: self.json(404,{"error":"Not found"})
        except (ValueError,OverflowError) as e: self.json(400,{"error":str(e)})

    def do_POST(self):
        if urlparse(self.path).path!="/api/plan":
            self.json(404,{"error":"Not found"})
            return
        # No CORS, and no simple-form content types accepted.
        if self.headers.get("Content-Type")!="application/octet-stream":
            self.json(415,{"error":"Expected a raw .xlsx upload"})
            return
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=MAX_BYTES: raise ValueError("Upload must be between 1 byte and 5 MB")
            today,window,horizon=self.options()
            self.json(200,plan_all(*load(self.rfile.read(size)),today,window,horizon))
        except (ValueError,OverflowError) as e: self.json(400,{"error":str(e)})

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",args.port),Handler) as server:
        print(f"OpenProcure running at http://127.0.0.1:{args.port}",flush=True)
        server.serve_forever()

if __name__=="__main__":
    main()
