from pathlib import Path
import sqlite3,json,wave,numpy as np,os
from speech_text import speech,TAMIL_CUES,tamil_wav
root=Path('audio')
with sqlite3.connect('file:sessions.sqlite3?mode=ro',uri=True) as db:
    rows=[(sid,json.loads(r)) for sid,r in db.execute('select id,report from sessions where report is not null order by id desc')]
texts={f'ta-{key}-cue':text for key,text in TAMIL_CUES.items()}
texts.update({f'ta-{i}':speech(r,'ta') for i,r in rows})
seen={}
for key,text in texts.items():
    out=root/(key+'.wav')
    if text in seen:
        tmp=out.with_suffix('.tmp.wav')
        tmp.write_bytes(seen[text].read_bytes())
        tmp.replace(out)
    else:
        tamil_wav(text,out)
        seen[text]=out
    with wave.open(str(out)) as w:
        assert w.getframerate()==16000
        x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
        assert np.max(np.abs(x))>1500 and len(x)>16000
        if 'cue' in key or key in ['ta-135','ta-130','ta-131']:print(key,len(x)/16000,flush=True)
print('Verified',len(texts),'files',len(seen),'distinct utterances')
