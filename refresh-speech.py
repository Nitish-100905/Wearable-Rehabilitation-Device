from speech_text import *
import sqlite3,json,subprocess
root=Path('audio')
for key,text in TAMIL_CUES.items():tamil_wav(text,root/('ta-'+key+'-cue.wav'))
rows=[(i,json.loads(r)) for i,r in sqlite3.connect('file:sessions.sqlite3?mode=ro',uri=True).execute('select id,report from sessions where report is not null order by id desc')]
batch=[]
for sid,r in rows:
 en=speech(r)
 assert not any(x in en.lower() for x in ['plan','reference','starting point']), (sid,en)
 tamil_wav(speech(r,'ta'),root/f'ta-{sid}.wav')
 batch.append(json.dumps(dict(text=en,output_file=str((root/f'{sid}.clean.wav').resolve()))))
print(len(batch),'Tamil sessions',flush=True)
for n in range(0,len(batch),12):
 subprocess.run([r'D:\piper\piper.exe','--model',r'D:\piper\voices\en_US-amy-medium.onnx','--json-input'],input='\n'.join(batch[n:n+12])+'\n',text=True,capture_output=True,check=True)
 for sid,r in rows[n:n+12]:
  f=root/f'{sid}.clean.wav'
  with wave.open(str(f)) as w:assert w.getnframes()>10000
  f.replace(root/f'{sid}.wav')
 print('English',n+len(rows[n:n+12]),flush=True)
