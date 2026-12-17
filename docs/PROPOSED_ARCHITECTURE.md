# Local research application
```mermaid
flowchart LR
Simulator --> Frame
ESP32Decoder --> Frame
Frame --> RawStorage
Frame --> Calibration --> Quality --> Segmentation
Segmentation --> Rules
Segmentation --> DTW
Segmentation --> CNN
Rules --> Arbitration
DTW --> Arbitration
CNN --> Arbitration
History --> Arbitration
Arbitration --> ApprovedFeedback --> Voice
Arbitration --> SQLite --> Dashboard
```
A local Python service owns versioned prescriptions, role checks, session state and the SQLite database. Patient and clinician views share the API. Sessions bind patient, prescription snapshot, acquisition provenance, calibration and placement. Store frame sequences and structured reports under session identity. An individual baseline must match acquisition and processing context. Gemma can select from approved equivalent wording and Piper runs after assessment. Train the new CPU temporal classifier on separate simulated subjects. Preserve preprocessing and label order in its checkpoint.
