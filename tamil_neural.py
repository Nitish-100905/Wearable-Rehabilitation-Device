"""Local Tamil speech. Model attribution and non-commercial license in tamil_voice/README.md."""
import json, re, unicodedata, wave
from functools import lru_cache
from pathlib import Path
from threading import Lock
from tempfile import NamedTemporaryFile
import numpy as np

ROOT=Path(__file__).resolve().parent/'tamil_voice'
RATE=16000
_lock=Lock()

@lru_cache(maxsize=1)
def engine():
    import onnxruntime as ort
    config=ort.SessionOptions()
    config.intra_op_num_threads=3
    config.inter_op_num_threads=1
    model=ROOT/'model.onnx'
    if not model.exists():model=ROOT/'model_quantized.onnx'
    net=ort.InferenceSession(str(model),sess_options=config,providers=['CPUExecutionProvider'])
    return net,json.loads((ROOT/'vocab.json').read_text(encoding='utf8'))

@lru_cache(maxsize=128)
def phrase(text):
    net,vocab=engine()
    text=unicodedata.normalize('NFC',text)
    ids=[0]
    for ch in text:
        if ch not in vocab:raise ValueError('Unsupported character in Tamil voice input: '+repr(ch))
        ids.extend([vocab[ch],0])
    inputs=np.asarray([ids],dtype=np.int64)
    raw=net.run(['waveform'],{'input_ids':inputs,'attention_mask':np.ones_like(inputs)})[0].ravel()
    if not np.isfinite(raw).all() or len(raw)<RATE*.18 or np.max(np.abs(raw))<.002:
        raise RuntimeError('Invalid neural voice output')
    # Retain soft consonants, and fade just the edges where phrases meet.
    voiced=np.flatnonzero(np.abs(raw)>.009*np.max(np.abs(raw)))
    x=raw[max(0,voiced[0]-800):voiced[-1]+1200].copy()
    edge=min(120,len(x)//3)
    fade=np.linspace(0,1,edge)
    x[:edge]*=fade
    x[-edge:]*=fade[::-1]
    x*=min(.099/max(.001,float(np.sqrt(np.mean(x*x)))),.93/np.max(np.abs(x)))
    return (x*32767).astype('<i2').tobytes()

def tamil_wav(text,path):
    path=Path(path)
    with _lock:
        sentences=[s.strip() for s in re.split(r'[.!?।]+',text) if s.strip()]
        if not sentences:raise ValueError('Empty Tamil feedback')
        pcm=bytes(1600)+bytes(int(RATE*.22)*2).join(phrase(s) for s in sentences)+bytes(4800)
        with NamedTemporaryFile(dir=path.parent,suffix='.wav',delete=False) as f:
            temp=Path(f.name)
            with wave.open(f,'wb') as out:
                out.setparams((1,2,RATE,0,'NONE','not compressed'))
                out.writeframes(pcm)
        temp.replace(path)
