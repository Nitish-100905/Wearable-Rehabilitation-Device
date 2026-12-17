# Upper-limb rehabilitation monitor
Local Windows simulation application. Open PowerShell in this directory.

```powershell
.\.venv\Scripts\python app.py --create-clinician clinician
.\.venv\Scripts\python app.py
```

Open http://127.0.0.1:8765. The clinician creates a patient login and assigns a prescription. Sign in as that patient in another browser profile, choose a simulated scenario and start. Stop to persist the elapsed samples and assessment. Expand a session in either view to inspect progress. Clinicians can download the session assessment.

For a fresh installation use Python 3.12, run `py -3.12 -m venv .venv` then `.\.venv\Scripts\python -m pip install -r requirements.txt`. Port already used: start with `--port 8766`.

```powershell
.\.venv\Scripts\python -m unittest discover -v
.\.venv\Scripts\python train.py --filters 20 --epochs 60
```

The shipped movement.npz contains learned temporal kernels, classification weights, normalization and feature ordering. Training replaces the local model and movement.json. Class metrics and confusion matrix in that file use simulated holdout subjects only.

Optional local speech: set PIPER_EXE and PIPER_VOICE to an installed Piper executable and ONNX voice with its companion JSON. Set GEMMA_MODEL to an installed Ollama Gemma tag to enable approved wording selection at localhost:11434. Speech runs in a background thread. Reopen the summary after audio generation. Audio and SQLite contain private session information. Restrict the directory to authorized Windows accounts. This loopback research server is intended for local use.

## Simulation and firmware
acquisition.CHANNELS defines every ID, position, type and calibrated unit. Frames share one elapsed timestamp in seconds. The simulator uses a smooth cyclic flexion, linked segment rotations, gravity projections and angular velocities. The palm signal is relative pressure. ADC-like raw values use a simulated linear transfer; IMU raw values use arbitrary device counts. Baseline, scale, noise and drift are engineering assumptions. Segment orientations describe a planar movement, not validated human biomechanics. Repetition generation uses prescribed tempo; segmentation independently detects completed excursions. Absolute timestamps are session start plus frame time. Use simulate() parameters for sampling, faults, drift, speed, amplitude and noise. In hardware mode supply a verified decoder to esp32_frames. Confirm packet framing, clock, scale, axis mapping, calibration and synchronization with the firmware team before enabling capture in the UI.

## Source inventory
acquisition.py contains acquisition and simulation. assessment.py implements segmentation and weighted DTW. review.py binds prescriptions, per-cycle measurements, model predictions and feedback arbitration. learning.py and train.py implement inference and training. feedback.py integrates optional local services. app.py owns authentication, database transactions, views and report delivery. test_app.py and test_pipeline.py exercise the application and processing modules.

## Whole-arm CNN v4

Run `.venv\Scripts\python train_arm.py` to regenerate whole_arm.npz and whole_arm.json. The fixed seeds in train_arm.py separate training, validation and final simulation draws. Test results measure agreement with synthetic labels from the same generator. The near subset includes measured relative span or duration within 0.03 of a tolerance boundary. Exact match requires all six binary labels to agree.

Each segmented repetition is resampled to 32 points. A shared temporal convolution uses target-normalized selected movement, its gradient, chest angular velocity scaled by prescribed tempo, elapsed time, duration relative to prescription and prescribed tolerances. The selected movement can be an individual calibrated channel or a derived IMU or finger signal. Labels use measured span and time, plus simulator settings for irregular shape and compensation. The CNN has no explicit rule flags, threshold margins or DTW scores. Live voice prompts still use the cue logic. CNN review runs after recording. Older sessions retain their stored reports.

All 11 exercises are simulated individually. No physical validation, simultaneous multi-joint task recognition or patient-level generalization is established. Use the clinician dashboard's Create patient account link for new accounts. Both dashboards exclude credential forms.
