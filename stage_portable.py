from pathlib import Path
import shutil,zipfile,json,train_multilabel
root=Path('pack_staging/RehabMonitor')
src=root/'source'
src.mkdir(exist_ok=True)
for n in ('acquisition across app arm assessment borderline_probe boundary_model calibration coaching cues dashboard learning multilabel plans prescriptions reach review roster series_feedback signal_model speech_text studio tamil_neural trends visits whole_arm').split():
 shutil.copy2(n+'.py',src)
for pattern in ('train*.py','test_*.py','*.npz','*.json','*.js','*.css','requirements.txt'):
 for f in Path('.').glob(pattern):shutil.copy2(f,src)
p=src/'train_multilabel.py'
p.write_text(p.read_text(encoding='utf8').replace('    ratios=[]','    if not (Path(__file__).parent/"data/public/uci730.zip").is_file():\n        return np.array('+repr(train_multilabel.timing_prior().tolist())+')\n    ratios=[]'),encoding='utf8')
(src/'audio').mkdir(exist_ok=True)
for f in Path('audio').glob('*-cue.wav'):shutil.copy2(f,src/'audio')
(src/'tamil_voice').mkdir(exist_ok=True)
for f in ('README.md','model.onnx','config.json','tokenizer_config.json','vocab.json'):
 shutil.copy2(Path('tamil_voice')/f,src/'tamil_voice')
rt=root/'runtime'
with zipfile.ZipFile('portable-py312.zip') as z:
 assert not z.testzip()
 z.extractall(rt)
(rt/'python312._pth').write_text('python312.zip\n.\nLib/site-packages\n../source\n')
site=Path('.venv/Lib/site-packages')
for path in site.iterdir():
 if not path.is_dir() or path.name.startswith(('pip','__')):continue
 shutil.copytree(path,rt/'Lib/site-packages'/path.name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.pyo','*.exe','direct_url.json','tests','test','*.pdb'),dirs_exist_ok=True)
print('Staged',sum(f.stat().st_size for f in root.rglob('*') if f.is_file())//1000000,'MB')
