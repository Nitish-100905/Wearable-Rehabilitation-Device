from pathlib import Path
import json,subprocess,hashlib,series_feedback,speech_text
root=Path('pack_staging/RehabMonitor/english')
root.mkdir(exist_ok=True,parents=True)
phrases=set()
def add(t):
    phrases.update(s.strip()+'.' for s in t.split('.') if s.strip())
add('There were too few reliable readings. Please ask your clinician to review the recording.')
for key in ['elbow','shoulder','rotation','wrist','fist','palm','thumb','index','middle','ring','little','reach']:
 for status in ['met','outside']:
  for diff in [-5,0,5]:
   for speed in [None,1,8]:
    m={k:dict(status=status,valid=True,difference=diff,target=50,metric=k) for k in ('count','range','tempo')}
    rx={'primary':key,'coordinated':key=='reach'}
    h=[dict(id=2,span=50,chest=3)] if diff else []
    r={'metrics':list(m.values()),'feedback':{},'reach':{'rows':[{'rule':'Within range'}]*8 if diff==0 else [],'chest':speed==8}}
    summary,motion,_=series_feedback.describe_set(rx,r,m,h,speed)
    r['coaching']=dict(summary=summary,motion=motion,history=h)
    add(speech_text.speech(r))
for scores in [[24,12],[1,1],[12,24],[9,22,7]]:
 add(speech_text.trend({'across_plans':{'errors':scores,'improved':scores==[24,12]}},False))
add('You were closer to the goal than last time.')
add('You were about as close to the goal as last time.')
add('Your elbow bend during the reach matched the goal.')
mapping={s:hashlib.sha256(s.encode()).hexdigest()[:16]+'.wav' for s in sorted(phrases)}
(root/'phrases.json').write_text(json.dumps(mapping,indent=2))
batch=[json.dumps(dict(text=s,output_file=str((root/f).resolve()))) for s,f in mapping.items() if not (root/f).exists()]
print('Rendering',len(batch),flush=True)
if batch:subprocess.run([r'D:\piper\piper.exe','--model',r'D:\piper\voices\en_US-amy-medium.onnx','--json-input'],input='\n'.join(batch)+'\n',text=True,capture_output=True,check=True)
print(len(list(root.glob('*.wav'))))
