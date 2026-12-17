import app,sqlite3,secrets,sys
db=sqlite3.connect(':memory:')
with sqlite3.connect('file:sessions.sqlite3?mode=ro',uri=True) as source:source.backup(db)
db.row_factory=sqlite3.Row
db.execute("update users set hash=? where name='Patient 8'",(app.key(sys.stdin.readline().strip(),db.execute("select salt from users where name='Patient 8'").fetchone()[0]),))
db.execute("update users set hash=? where name='Clinician'",(app.key(sys.stdin.readline().strip(),db.execute("select salt from users where name='Clinician'").fetchone()[0]),))
def serve(env,start):
 try:s,h,b=app.route(db,env)
 except PermissionError:s,h,b='403 Forbidden',[],b''
 start(s,h or [('Content-Type','text/html; charset=utf-8')])
 return [b]
server=app.make_server('127.0.0.1',0,serve)
print(server.server_port,flush=True)
server.serve_forever()
