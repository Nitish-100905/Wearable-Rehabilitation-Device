# Delivery sequence
1. Inspect reference inputs and artifacts, document traced paths.
2. Define sensor units, calibrations and versioned prescription schema. Verify complete frames, faults and repeatability.
3. Implement filtering, segmentation and DTW. Check identity, unequal lengths, gaps and partial repetitions.
4. Train the temporal classifier on simulated subjects and evaluate a separate holdout. Load the saved checkpoint during inference.
5. Connect arbitration, baseline matching and feedback to one session recording. Test contradiction and fallback.
6. Add SQLite, local authentication, session lifecycle and the patient/clinician views. Test role isolation and persist/reload.
7. Exercise the complete software workflow. Document hardware and external-service limitations.
