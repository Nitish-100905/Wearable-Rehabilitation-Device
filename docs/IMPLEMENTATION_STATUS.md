# Reference status
| Capability | Evidence category |
|---|---|
| Mock acquisition, calibration phases and example sessions | Simulated, source and CSV artifacts inspected |
| Threshold segmentation, metrics and trend history | Implemented in source, execution unverified |
| CNN training, inference and synthetic evaluation | Implemented in source, saved results reviewed |
| Deterministic plus CNN arbitration | Partial, separate input streams |
| Flask dashboard, Gemma, Piper | Implemented in source, reference runtime unverified |
| Four-IMU acquisition, ESP32 framing, multichannel DTW | Incomplete in the inspected runtime |
| Role-based applications and database | No implementation established |
| Physical and clinical validation | Unverified |

## New application
Software tested in simulation: 31-channel acquisition, calibration and fault handling, completed cycles, DTW, CNN inference, evidence arbitration, authenticated patient/clinician workflows, persisted reports and personal baseline comparison. CPU training and holdout evaluation completed. Piper synthesis software tested. Gemma adapter implemented, local model execution unverified. ESP32 decoder boundary implemented, firmware and physical validation pending. See DEVELOPMENT_PROGRESS.md and KNOWN_ISSUES.md.
