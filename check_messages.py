import app,tempfile,sqlite3,subprocess,os
from pathlib import Path
from threading import Thread
from wsgiref.simple_server import make_server
with tempfile.TemporaryDirectory() as temp:
    app.DB=Path(temp)/"test.sqlite3"
    with sqlite3.connect(app.DB) as db:
        app.init(db)
        app.account(db,'Test Clinician','isolated-clinician','clinician',None)
        for i in (1,2):
            patient='Test '+str(i)
            app.account(db,patient,'isolated-patient','patient','Test Clinician')
            import json
            db.execute("insert into rx(patient,body) values(?,?)",(patient,json.dumps(app.prescription())))
    db.close()
    with make_server('127.0.0.1',0,app.application) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:subprocess.run(['node','check-messages.cjs',str(server.server_port)],check=True)
        finally:server.shutdown()
