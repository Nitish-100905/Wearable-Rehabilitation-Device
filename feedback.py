import json,os,subprocess,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from speech_text import speech,tamil_wav
import logging

worker=ThreadPoolExecutor(max_workers=1)
def render(report,sid):
    approved=speech(report)
    directory=Path(__file__).with_name("audio")
    directory.mkdir(exist_ok=True)
    try:
        tamil_wav(speech(report,"ta"),directory/f"ta-{sid}.wav")
    except (OSError,RuntimeError,AttributeError):
        logging.exception("Could not render Tamil audio")
    model=os.getenv("GEMMA_MODEL")
    if model:
        variants=[approved,"Session summary. "+approved]
        prompt=json.dumps({"evidence":report["metrics"],"approved_variants":variants,"instruction":"Return one approved variant verbatim."})
        try:
            req=urllib.request.Request("http://127.0.0.1:11434/api/generate",json.dumps(dict(model=model,prompt=prompt,stream=False)).encode(),{"Content-Type":"application/json"})
            with urllib.request.urlopen(req,timeout=12) as response: candidate=json.load(response)["response"].strip()
            if candidate in variants: approved=candidate
        except (OSError,ValueError,KeyError): pass
    voice=os.getenv("PIPER_VOICE")
    if voice:
        tmp=directory/f"{sid}.tmp.wav"
        try:
            subprocess.run([os.environ["PIPER_EXE"],"--model",voice,"--output_file",str(tmp)],input=approved,text=True,capture_output=True,check=True,timeout=30)
            tmp.replace(directory/f"{sid}.wav")
        except (OSError,KeyError,subprocess.SubprocessError): tmp.unlink(missing_ok=True)
