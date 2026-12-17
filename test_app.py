import http.cookiejar,json,sqlite3,tempfile,threading,unittest,urllib.request
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from wsgiref.simple_server import make_server
import app
from acquisition import simulate
from review import assess,prescription,arbitrate

class Workflow(unittest.TestCase):
    def test_http(self):
        with tempfile.TemporaryDirectory() as d:
            old=app.DB
            app.DB=Path(d)/"test.db"
            self.addCleanup(setattr,app,"DB",old)
            with sqlite3.connect(app.DB) as db:
                app.init(db);app.account(db,"clinician","research-pass","clinician",None)
            db.close()
            server=make_server("127.0.0.1",0,app.application)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            def call(client,path,**fields):
                data=urlencode(fields).encode() if fields else None
                with client.open(f"http://127.0.0.1:{server.server_port}/"+path,data) as response:return response.read().decode()
            def client():return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            try:
                c,p=client(),client()
                self.assertIn("Clinician dashboard",call(c,"login",name="clinician",password="research-pass"))
                self.assertNotIn('type="password"',call(c,""))
                self.assertIn('autocomplete="new-password"',call(c,"new-patient"))
                call(c,"patient",patient="patient1",password="patient-pass")
                call(c,"prescribe",patient="patient1",name="Finger",primary="index",category="flexion",target=50,reps=2,tempo=2,instructions="Follow the exercise.")
                self.assertIn("Finger",call(p,"login",name="patient1",password="patient-pass"))
                self.assertNotIn('type="password"',call(p,""))
                with self.assertRaises(HTTPError):call(p,"new-patient")
                with self.assertRaises(HTTPError):call(p,"patient",patient="other",password="other-password")
                self.assertNotIn('Rules and reference JSON',call(c,""))
                self.assertIn('name="range_tol"',call(c,""))
                self.assertIn("question",call(p,"message",patient="patient1",body="question <test>"))
                state=json.loads(call(c,"updates"))[0]
                self.assertEqual(state["pending"],["patient1"])
                self.assertIn("&lt;test&gt;",state["thread"])
                with self.assertRaises(HTTPError):call(p,"message",patient="other",body="private")
                call(c,"message",patient="patient1",body="reply")
                state=json.loads(call(p,"updates"))[0]
                self.assertIn("reply",state["thread"])
                self.assertEqual(state["pending"],[])
                for sid in (1,2):
                    self.assertIn("Live progress",call(p,"start",scenario="correct"))
                    with sqlite3.connect(app.DB) as db:db.execute("UPDATE sessions SET started=started-10 WHERE id=?",(sid,))
                    db.close()
                    call(p,"stop",submit="1")
                    r=json.loads(call(c,f"report/{sid}"))
                    self.assertEqual(len(r["cycles"]),2);self.assertEqual(len(r["probabilities"]),6)
                self.assertIsNotNone(r["change"])
                self.assertIn("Full assessment JSON",call(c,""))
            finally:
                server.shutdown();thread.join();server.server_close()
    def test_arbitration(self):
        rx=prescription()
        missing=assess(list(simulate(missing=1)),rx)
        self.assertEqual(missing["feedback"]["category"],"quality")
        self.assertEqual(arbitrate([],0,{"incorrect":.99},1,None,rx)["category"],"review")
        self.assertEqual(arbitrate([],0,{"correct":.99},1,None,rx)["category"],"met")
