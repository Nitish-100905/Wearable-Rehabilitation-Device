# Local HTTP interface
Bind to loopback. Requests carry a session cookie. POST form fields use application/x-www-form-urlencoded. Successful mutations redirect to the role-specific home page. The service checks patient ownership before delivering reports or audio.

| Method and path | Access | Input or result |
|---|---|---|
| GET / | All | Login or role dashboard |
| POST /login | All | name, password |
| POST /logout | Signed in | Revoke session |
| POST /patient | Clinician | patient, password; creates account and starter prescription |
| POST /prescribe | Treating clinician | patient, name, category, primary, target, reps, tempo, instructions, optional options JSON |
| POST /start | Patient | scenario; binds latest prescription version |
| POST /stop | Patient | Save elapsed recording and report |
| GET /report/{id} | Owner or treating clinician | JSON containing per-cycle source indices, measurements, trajectory alignment, probabilities, baseline and feedback reason |
| GET /audio/{id} | Owner or treating clinician | WAV after optional synthesis |

Advanced prescription settings accept channels, weights, scales, reference (rows of calibrated values in channel order), range_tol, tempo_tol, dtw_limit and messages. Each prescription submission creates a new version. Example adjustment: `{"tempo_tol":0.20,"dtw_limit":0.35}`. Units are degrees for flex, relative pressure for palm, degrees/second for gyro and m/s² for acceleration. The simulator supports primary flex and palm channels. Interpret the count and ROM as estimates from the observed threshold-defined cycle intervals.
