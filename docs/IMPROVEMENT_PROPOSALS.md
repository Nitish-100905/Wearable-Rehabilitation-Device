# Engineering changes
| Limitation | Change and benefit | Dependencies and test | Effort / priority |
|---|---|---|---|
| Different rule and CNN inputs | Analyze windows from one stored recording for reproducibility | Frame contract, verify provenance end to end | High, essential |
| Three legacy IMUs | Explicit position and axis schema includes chest | Simulator and packet adapter, verify 31 channels | Medium, essential |
| Threshold fragments | Require return to baseline and reset across missing data | Timestamped filtered samples, partial-cycle tests | Medium, essential |
| History CSV conflates contexts | Restrict comparisons by patient, placement, source and prescription/calibration version | SQLite, mismatched baseline tests | Medium, essential |
| Free-form feedback and blocking audio | Restrict output to approved text and queue speech | Ollama/Piper optional, fallback tests | Medium, essential |
| Synthetic model domain | Collect paired hardware recordings later for independent external evaluation | Physical equipment and approved collection protocol | High, future |
