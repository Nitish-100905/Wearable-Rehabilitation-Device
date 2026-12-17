import app,sqlite3,secrets,sys
db=sqlite3.connect(':memory:')
with sqlite3.connect('file:sessions.sqlite3?mode=ro',uri=True) as source:source.backup(db)
db.row_factory=sqlite3.Row
db.execute("update users set hash=? where name='Patient 1'",(app.key(sys.stdin.readline().strip(),db.execute("select salt from users where name='Patient 1'").fetchone()[0]),))
db.execute("update users set hash=? where name='Clinician'",(app.key(sys.stdin.readline().strip(),db.execute("select salt from users where name='Clinician'").fetchone()[0]),))
import tempfile,os,feedback
from pathlib import Path
tmp=tempfile.TemporaryDirectory()
app.ROOT=Path(tmp.name)
feedback.__file__=str(app.ROOT/'feedback.py')
for name in ['studio.css','studio.js','progress.js','pose.js']:
 (app.ROOT/name).write_bytes(Path(name).read_bytes())
(app.ROOT/'audio').mkdir()
for name in Path('audio').glob('*cue.wav'):(app.ROOT/name).write_bytes(name.read_bytes())
os.environ['PIPER_EXE']=r'D:\piper\piper.exe'
os.environ['PIPER_VOICE']=r'D:\piper\voices\en_US-amy-medium.onnx'
def serve(env,start):
 try:s,h,b=app.route(db,env)
 except FileNotFoundError:s,h,b='404 Not Found',[],b''
 except PermissionError:s,h,b='403 Forbidden',[],b''
 start(s,h or [('Content-Type','text/html; charset=utf-8')])
 return [b]
server=app.make_server('127.0.0.1',0,serve)
print(server.server_port,flush=True)
server.serve_forever()
