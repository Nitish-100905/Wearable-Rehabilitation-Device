# Multi-label repetition assessment
Run train_multilabel.py using the project virtual environment and the downloaded data/public/uci730.zip. The earlier train.py and movement.npz reproduce the legacy single-label experiment. New sessions store the model version and independent scores per repetition. Earlier session reports retain their original predictions. Live spoken cues continue to use measured movement against the prescription.

## Public recordings reviewed
Aras Yurtman and Billur Barshan, Physical Therapy Exercises (2014), UCI, CC BY 4.0. https://doi.org/10.24432/C5JK60
The downloaded archive contains real 25 Hz inertial recordings, 40 subject/exercise template-time files and individual execution-type annotations. The timing prior uses the ratio of fast to correct template durations per subject/exercise. Training clips those ratios to 0.44–0.66 after random variation. The archive has no glove flex or palm pressure and no verified simultaneous short-and-fast tags. No raw public recordings enter the supervised 31-channel network.

UI-PRMD (Vakanski et al.) contains Kinect and Vicon joint angles and positions with correct/incorrect examples. Reviewed its catalog for trajectory analysis suitability. Its label granularity and modalities differ from this classifier. https://zenodo.org/records/23104965

## Training and evidence
The generated labels encode independently assigned simulation conditions for range, tempo, waveform distortion and chest movement. Inputs are 31 resampled sensor channels, the prescribed primary signal scaled to target and observed window duration relative to prescribed tempo. Six sigmoid heads use binary cross-entropy. A score of at least 0.5 selects a label. Empty label sets mean that the model flagged no issue. Scores have not been calibrated on physical recordings.

Data generation varies prescribed target, tempo, speed, amplitude, sensor noise, sample frequency and drift. Validation loss selects the checkpoint; test groups are disjoint. See multilabel.json for per-label metrics and exact-set counts. The ranges of excursion and pace deliberately separate many classes. These results do not establish accuracy close to decision thresholds, on unseen simulators, or on patients.
