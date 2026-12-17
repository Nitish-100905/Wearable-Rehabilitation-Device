# Verification record · 14 December 2026
Completed source inspection, architecture, simulator and decoder boundary, signal processing, weighted DTW, CNN training and inference, SQLite persistence, patient and clinician views, longitudinal reports and feedback. The final software suite exercised nine test methods successfully. The HTTP integration test started a real loopback WSGI server, signed in both roles, assigned a prescription, rejected an unauthorized mutation, recorded two simulated sessions, checked predictions and verified an individual baseline.

The new 31-channel CNN classified 88 of 108 held-out simulated repetitions correctly. The 18 training, four validation and six test virtual subject IDs were disjoint. See movement.json for the full matrix and per-class metrics. The original models' archived evaluation was reviewed separately. Neither original checkpoint was overwritten.

Piper generated a readable WAV with 38,714 audio frames on the host. The Ollama endpoint was unavailable. The tested default assessment path uses approved deterministic text. No physical sensor or clinical evaluation took place.

The new environment uses Python 3.12 and NumPy 2.3.5. Package index connections reset, so a matching local NumPy distribution was copied into the isolated environment. The web application uses Python's standard library. See README for entry points and source inventory.
