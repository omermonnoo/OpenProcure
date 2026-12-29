from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import urlopen, Request
from urllib.error import HTTPError
import json
import unittest
from openprocure.server import Handler

class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()
    def test_page(self):
        with urlopen(self.url) as r: self.assertIn(b"OpenProcure",r.read())
    def test_sample_and_import(self):
        query="?date=2026-01-01"
        with urlopen(self.url+"/api/sample"+query) as r: expected=json.load(r)
        with urlopen(self.url+"/template.xlsx"+query) as r: workbook=r.read()
        req=Request(self.url+"/api/plan"+query,data=workbook,headers={"Content-Type":"application/octet-stream"})
        with urlopen(req) as r: self.assertEqual(json.load(r),expected)
    def test_invalid_upload(self):
        req=Request(self.url+"/api/plan",data=b"invalid",headers={"Content-Type":"application/octet-stream"})
        with self.assertRaises(HTTPError) as error: urlopen(req)
        self.assertEqual(error.exception.code,400)
