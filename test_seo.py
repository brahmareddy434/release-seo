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

    def test_json_resource_classification(self):
        def check(code,mime,body):
            def get(url):
                if url.endswith("/"):
                    return code,mime,"",body
                return 404,"","",""
            report=seo.audit(self.cfg,get)
            self.assertIsNone(report["score"])
            self.assertEqual(report["reviewed"],0)
            self.assertNotIn("private-value",seo.json.dumps(report))
            seo.enrich(report,dict(self.cfg,draft=True),lambda *args:self.fail("Unexpected AI call"))
            return report["pages"][0]
        for mime in ("application/json; charset=utf-8","application/ld+json"):
            row=check(200,mime,'{"item":"private-value"}')
            self.assertEqual(row["kind"],"JSON resource")
            self.assertEqual(row["issues"],[])
        for malformed in ("{","NaN"):
            self.assertIn("Check JSON syntax and response size",check(200,"application/json",malformed)["issues"])
        self.assertEqual(check(404,"application/json","{}")["state"],"404")
        self.assertTrue(check(503,"application/json","{}")["issues"])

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
        import portal,threading,http.client,json
        with tempfile.TemporaryDirectory() as d,patch.object(seo,"DATA",seo.Path(d)):
            portal.init()
            portal.THROTTLE.clear()
            server=portal.ThreadingHTTPServer(("127.0.0.1",0),portal.Handler)
            server.host=f"127.0.0.1:{server.server_port}"
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            jar={}
            def req(user,path,data=None,status=200,extra=None):
                h={"Origin":"http://"+server.host,"X-Workspace":"1","Content-Type":"application/json","Cookie":jar.get(user,"")}
                h.update(extra or {})
                c=http.client.HTTPConnection(server.host,timeout=6)
                try:
                    c.request("GET" if data is None else "POST",path,None if data is None else json.dumps(data),h)
                    r=c.getresponse()
                    text=r.read()
                    if r.getheader("Set-Cookie"):
                        self.assertIn("HttpOnly",r.getheader("Set-Cookie"))
                        jar[user]=r.getheader("Set-Cookie").split(";")[0]
                    self.assertEqual(r.status,status,(path,text[:120]))
                    return text if path=="/" else json.loads(text)
                finally:
                    c.close()
            def signup(user,invite=""):
                req(user,"/register",dict(email=user+"@example.test",password="DemoPassword-for-tests",company=user+" Labs",invite=invite))
            try:
                self.assertNotIn(b"__NONCE__",req("a","/"))
                req("a","/.env",status=404)
                req("a","/workspace",status=401)
                req("a","/workspace",status=403,extra={"Host":"other.example"})
                req("a","/scan",{},403,{"Origin":"http://other.example"})
                signup("a")
                signup("b")
                one=req("a","/workspace")
                two=req("b","/workspace")
                self.assertNotEqual(one["id"],two["id"])
                req("a","/settings",dict(one["prefs"],company="Acme",topic="Camping gear",brand="Outdoor",market="India"))
                self.assertEqual(req("b","/workspace")["prefs"]["market"],"Global")
                self.assertEqual(req("a","/workspace")["prefs"]["market"],"India")
                req("a","/scan",dict(authorized=True,url="https://sample.test/"),400)
                proof=req("a","/proof",dict(url="https://sample.test/"))
                self.assertNotEqual(proof,req("b","/proof",dict(url="https://sample.test/")))
                with patch.object(seo,"fetch",return_value=(200,"text/plain","",proof["content"])),patch.object(seo,"execute",return_value=9):
                    req("a","/scan",dict(authorized=True,url="https://sample.test/"))
                result=req("a","/scan",dict(demo=True))
                path="/report/"+str(result["id"])
                self.assertEqual(req("a",path)["reviewed"],3)
                req("b",path,status=404)
                self.assertEqual(req("b","/workspace")["runs"],[])
                code=req("a","/invite",dict(role="viewer"))["invite"]
                signup("v",code)
                req("v","/scan",dict(demo=True),403)
                req("v","/invite",dict(role="owner"),403)
                req("v","/settings",{},403)
                req("v",path)
                req("x","/register",dict(email="x@example.test",password="DemoPassword-for-tests",invite=code),400)
                req("a","/remove",dict(email="v@example.test"))
                req("v",path,status=401)
                old=jar["a"]
                req("a","/logout",{})
                jar["a"]=old
                req("a",path,status=401)
                req("a","/login",dict(email="a@example.test",password="DemoPassword-for-tests"))
                self.assertEqual(len(req("a","/workspace")["runs"]),1)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()

    def test_tenant_credentials_and_budgets(self):
        import portal
        with tempfile.TemporaryDirectory() as d,patch.object(seo,"DATA",seo.Path(d)),patch.dict(seo.os.environ,{"GSC_ACCESS_TOKEN":"test","OPENAI_API_KEY":"test"}):
            for user in ("one","two"):
                tenant=dict(id=user,linked=(user=="one"),prefs='{"budget":1}')
                with portal.scoped(tenant):
                    self.assertEqual(seo.setting("OPENAI_API_KEY"),"test" if user=="one" else None)
                    self.assertEqual(seo.setting("GSC_ACCESS_TOKEN"),"test" if user=="one" else None)
                    seo.reserve("OpenAI")
                    with self.assertRaises(ValueError):
                        seo.reserve("OpenAI")
                    with seo.db() as c:
                        self.assertEqual(c.execute("SELECT count(*) FROM calls").fetchone()[0],1)

    def test_private_and_custom_exclusions(self):
        import portal
        with portal.scoped(dict(id="test",linked=False,prefs='{"exclude":["/partners"]}')):
            for path in ("/app/overview","/wiki/home","/partners","/partners/about","/private"):
                with self.assertRaises(ValueError):
                    seo.clean("https://example.test"+path)

    def test_ai_actions_need_matching_evidence(self):
        p=self.report["pages"][0]
        action=dict(url=p["url"],issue=p["issues"][0],fix="Check reference",measure="Recrawl")
        response=seo.json.dumps(dict(actions=[action,dict(action,url="https://unseen.test/"),dict(action,issue="invented")]))
        seo.advise(self.report,dict(context={}),lambda *args:(response,[]))
        self.assertEqual(self.report["actions"],[action])

    def test_work_queue(self):
        import portal
        team=dict(id="team",linked=False,email="editor@example.test",role="editor",prefs="{}")
        with tempfile.TemporaryDirectory() as tmp,patch.object(seo,"DATA",seo.Path(tmp)):
            portal.init()
            with portal.scoped(team) as ctx:
                for _ in range(2):
                    seo.execute(self.cfg)
                page=next(p for p in self.report["pages"] if p["issues"])
                task=dict(id=1,url=page["url"],issue=page["issues"][0],state="In progress")
                def save(**updates):
                    return portal.operation(team,ctx,"/task",dict(task,**updates))
                save()
                updated=save(state="Ready to verify")
                for invalid in [dict(state="Fixed"),dict(id=999),dict(issue="other"),dict(url="unknown")]:
                    with self.assertRaises(portal.Reject):
                        save(**invalid)
                with self.assertRaises(portal.Reject):
                    portal.operation(dict(team,role="viewer"),ctx,"/task",task)
                self.assertEqual(portal.operation(team,ctx,"/report/1",{})["tasks"],[updated])
                self.assertEqual(portal.operation(team,ctx,"/report/2",{})["tasks"],[])
            other=dict(team,id="elsewhere")
            with portal.scoped(other) as ctx:
                seo.execute(self.cfg)
                self.assertEqual(portal.operation(other,ctx,"/report/1",{})["tasks"],[])

    def test_ask_and_review_scope(self):
        import portal
        tenant=dict(id="workspace",linked=False,email="owner@example.test",role="owner",
                    prefs='{"insights":true}')
        with tempfile.TemporaryDirectory() as tmp,patch.object(seo,"DATA",seo.Path(tmp)):
            portal.init()
            with portal.scoped(tenant) as ctx:
                self.report["config"]={"demo":False}
                with seo.db() as c:
                    c.execute("INSERT INTO runs(site,at,report) VALUES (?,?,?)",("sample",seo.stamp(),seo.json.dumps(self.report)))
                request=dict(id=1,question="How do I improve my page?")
                def ask():
                    return portal.operation(tenant,ctx,"/ask",request)
                with patch.object(seo,"model",return_value=('{"answer":"Check title","sources":["https://wrong.test/"]}',[])):
                    with self.assertRaises(portal.Reject):
                        ask()
                with patch.object(seo,"model",return_value=('{"answer":"Check title","sources":["https://example.test/"]}',[])):
                    self.assertEqual(ask()["answer"],"Check title")
                with patch.object(seo,"model",return_value=('{"answer":"Check","sources":["https://example.test/"]}',[])) as model:
                    request["focus"]="https://wrong.test/"
                    with self.assertRaises(portal.Reject):
                        ask()
                    model.assert_not_called()
                    request["focus"]="https://example.test/"
                    self.assertEqual(ask()["answer"],"Check")
                    self.assertNotIn("https://example.test/docs/start",model.call_args.args[1])
                edit=dict(id=1,url="https://example.test/",state="Approved")
                portal.operation(tenant,ctx,"/review",edit)
                result=portal.operation(tenant,ctx,"/report/1",{})
                self.assertEqual(result["decisions"][edit["url"]],"Approved")
                with self.assertRaises(portal.Reject):
                    portal.operation(dict(tenant,role="editor"),ctx,"/review",edit)
                with self.assertRaises(portal.Reject):
                    portal.operation(dict(tenant,role="viewer"),ctx,"/ask",request)

    def test_job_rechecks_proof_and_settings(self):
        import portal
        tenant=dict(id="third",linked=False,email="scheduler",role="owner",
                    prefs='{"brand":"Pilot","topic":"Outdoor gear","google":true}')
        with tempfile.TemporaryDirectory() as tmp,patch.object(seo,"DATA",seo.Path(tmp)):
            portal.init()
            with portal.scoped(tenant) as ctx:
                url="https://sample.test/"
                proof=portal.site_proof(tenant,url,True)
                request=dict(url=url,authorized=True)
                with patch.object(seo,"fetch",return_value=(200,"text/plain","","wrong")),patch.object(seo,"execute") as execute:
                    with self.assertRaises(portal.Reject):
                        portal.run(tenant,ctx,request,True)
                    execute.assert_not_called()
                with patch.object(seo,"fetch",return_value=(200,"text/plain","",proof["content"])),patch.object(seo,"execute",return_value=2):
                    with self.assertRaisesRegex(portal.Reject,"property mismatch"):
                        portal.run(tenant,ctx,request,True)
                    ctx["keys"]["GSC_SITE"]=url
                    self.assertEqual(portal.run(tenant,ctx,request,True),{"id":2})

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
