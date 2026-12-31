import unittest
from unittest.mock import patch
import tempfile
import seo


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.cfg=seo.config(dict(demo=True))
        self.report=seo.audit(self.cfg,seo.demo)

    def test_inventory(self):
        self.assertEqual(self.report["known"],4)
        self.assertEqual(self.report["reviewed"],3)
        self.assertFalse(self.report["complete"])
        self.assertLess(self.report["score"],100)
        self.assertEqual({p["kind"] for p in self.report["pages"]},{"Landing","Documentation","Product","Unknown"})
        self.assertTrue(any("broken link" in i for p in self.report["pages"] for i in p["issues"]))

    def test_robots(self):
        text="User-agent: *\nDisallow: /\nAllow: /docs/\nUser-agent: Googlebot\nDisallow:"
        self.assertTrue(seo.allowed(text,"Googlebot","/"))
        self.assertTrue(seo.allowed(text,"bingbot","/docs/start"))
        self.assertFalse(seo.allowed(text,"Claude-SearchBot","/"))
        self.assertFalse(next(p for p in self.report["pages"] if p["kind"]=="Product")["access"]["Claude-SearchBot"])

    def test_scope(self):
        for url in ("http://test.org","https://example.test/%61ccount","https://example.test/cart","https://example.test/?secret=a","https://localhost","https://127.0.0.1","https://example.test:8080"):
            with self.assertRaises(ValueError):
                seo.clean(url)
        with patch("socket.getaddrinfo",return_value=[(0,0,0,"",("127.0.0.1",443))]):
            with self.assertRaises(ValueError):
                seo.public_ip("example.com")

    def test_exclusion(self):
        def get(url):
            if url.endswith("/"):
                return 200,"text/html","noindex","<h1>Excluded</h1>"
            return 404,"","",""
        report=seo.audit(self.cfg,get)
        self.assertIsNone(report["score"])
        seo.enrich(report,dict(self.cfg,draft=True),lambda *args:self.fail("Unexpected model call"))
        self.assertEqual(report["drafts"],[])

    def test_citation_scope(self):
        self.assertTrue(seo.owned("https://example.test","https://docs.example.test/a"))
        self.assertFalse(seo.owned("https://example.test","https://notexample.test/a"))
        self.assertFalse(seo.owned("https://example.test","https://example.test.other.org"))

    def test_provider(self):
        def fake(n,q,search):
            if not search:
                return '{"drafts":[{"url":"https://other.test/","title":"fabricated","description":"x","answer":"a"}]}',[]
            if n=="Grok":
                raise ValueError("HTTP 429")
            return "Try Northwind",["https://example.test/"]
        seo.enrich(self.report,dict(self.cfg,draft=True,providers=["Claude","Grok"]),fake)
        self.assertFalse(self.report["drafts"])
        self.assertTrue(self.report["observations"][0]["cited"])
        self.assertTrue(self.report["observations"][0]["mention"])
        self.assertNotIn("cited",self.report["observations"][-1])

    def test_history(self):
        with tempfile.TemporaryDirectory() as d,patch.object(seo,"DATA",seo.Path(d)):
            seo.execute(self.cfg)
            seo.execute(self.cfg)
            with seo.db() as con:
                rows=con.execute("SELECT report FROM runs ORDER BY id").fetchall()
                self.assertEqual(seo.json.loads(rows[1][0])["previous"],self.report["score"])



    def test_local_http(self):
        import http.client
        import threading
        with tempfile.TemporaryDirectory() as d,patch.object(seo,"DATA",seo.Path(d)):
            server=seo.ThreadingHTTPServer(("127.0.0.1",0),seo.App)
            server.host=f"127.0.0.1:{server.server_port}"
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                def call(method,path,payload=None,headers=None):
                    conn=http.client.HTTPConnection(server.host,timeout=3)
                    try:
                        conn.request(method,path,payload,headers or {})
                        res=conn.getresponse()
                        return res.status,res.read()
                    finally:
                        conn.close()
                code,html=call("GET","/")
                self.assertEqual(code,200)
                self.assertIn(seo.TOKEN.encode(),html)
                self.assertNotIn(b"__NONCE__",html)
                self.assertEqual(call("POST","/scan","{}")[0],403)
                headers={"Origin":"http://"+server.host,"X-SEO":seo.TOKEN}
                code,raw=call("POST","/scan",'{"demo":true}',headers)
                self.assertEqual(code,200)
                path="/report/"+str(seo.json.loads(raw)["id"])
                self.assertEqual(seo.json.loads(call("GET",path)[1])["reviewed"],3)
                self.assertEqual(len(seo.json.loads(call("GET","/history")[1])["runs"]),1)
                self.assertEqual(call("GET","/.env")[0],404)
                self.assertEqual(call("GET","/history",headers={"Host":"other.example"})[0],403)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()

    def test_cap(self):
        with tempfile.TemporaryDirectory() as d,patch.object(seo,"DATA",seo.Path(d)):
            for i in range(12):
                seo.reserve("OpenAI")
            with self.assertRaises(ValueError):
                seo.reserve("Claude")

    def test_bad_robots_stops(self):
        with self.assertRaises(ValueError):
            seo.audit(self.cfg,lambda url:(503,"","",""))

    def test_real_response_shapes_with_simulated_transport(self):
        from unittest.mock import MagicMock
        for name,(_,prefix) in seo.PROVIDERS.items():
            conn=MagicMock()
            res=conn.getresponse.return_value
            res.status=200
            block=dict(type="text" if name=="Claude" else "output_text",text="Northwind")
            block["citations" if name=="Claude" else "annotations"]=[{"url":"https://example.test/docs"}]
            payload={"content":[block]} if name=="Claude" else {"output":[{"content":[block]}]}
            res.read.return_value=seo.json.dumps(payload).encode()
            env={prefix+"_MODEL":"mock",prefix+"_API_KEY":"local-test"}
            with patch.dict(seo.os.environ,env),patch.object(seo,"reserve"),patch.object(seo.http.client,"HTTPSConnection",return_value=conn):
                self.assertEqual(seo.model(name,"query",True),("Northwind",["https://example.test/docs"]))
                res.status=429
                with self.assertRaisesRegex(ValueError,"429"):
                    seo.model(name,"query",True)


    def test_search_console(self):
        requests=[]
        def fake(host,path,body,headers):
            self.assertEqual(host,"www.googleapis.com")
            self.assertIn("https%3A%2F%2Fexample.test%2F",path)
            requests.append(seo.json.loads(body))
            return {"rows":[]}
        with patch.dict(seo.os.environ,{"GSC_SITE":"https://example.test/","GSC_ACCESS_TOKEN":"test"}):
            results=seo.google_metrics("https://example.test",fake)
            self.assertEqual(len(requests),4)
            self.assertIsNone(results["periods"][0]["summary"])
            self.assertEqual(requests[3]["dimensions"],["query"])
            self.assertLess(requests[1]["endDate"],requests[0]["startDate"])
            with self.assertRaises(ValueError):
                seo.google_metrics("https://wrong.test",fake)


if __name__=="__main__":
    unittest.main()
