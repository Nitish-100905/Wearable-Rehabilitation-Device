import zipfile,hashlib,shutil,tempfile
from pathlib import Path
folder=Path('pack_staging/RehabMonitor')
out=Path('D:/condition-agnostic-rehabilitation-new/RehabMonitor-Windows-x64.zip')
with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for f in sorted(folder.rglob('*')):
  if not f.is_file() or '__pycache__' in f.parts:continue
  assert not f.name.endswith(('.sqlite3','.db','.log','.tmp','.pyc')) and 'sessions.sqlite' not in f.name
  if f.parent.name=='audio':assert f.name.endswith('-cue.wav')
  if f.suffix in ('.js','.py','.json','.cmd','.txt'):
   assert b'users\\nitish' not in f.read_bytes().lower(),f
  z.write(f,f.relative_to(folder.parent))
print('ZIP',out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
dest=Path(tempfile.mkdtemp(prefix='Rehab clean test '))
with zipfile.ZipFile(out) as z:
 print('entries',len(z.namelist()))
 z.extractall(dest)
print(dest/'RehabMonitor')
Path('last-clean-test.txt').write_text(str(dest/'RehabMonitor'))
