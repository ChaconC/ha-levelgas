# Integration design

`api.py` uses the HTTPS endpoint from Levelgas Android 9.5.2 with the existing
9.4.1 login payload. The old endpoint can return stale readings with HTTP 200,
so the client never falls back to it. Login
returns an account hash and session token. Subsequent requests use HTTP Basic
authentication with that pair and the public app identifier. Tank reads are
read-only. HTTP and application-level failures are checked separately, with one
bounded session-renewal attempt.

`config_flow.py` validates account access, selects a tank by its stable hash, and
rejects duplicate configuration. Reauthentication must retain access to that same
tank. Options configure polling, the smoothing window, timezone, tank capacity and critical threshold.

`coordinator.py` polls once for all tank entities. HA owns the poll scheduler,
availability and retry behavior. Session refresh is persisted in the config entry
without triggering an options reload. The small history buffer uses HA's Store
under `.storage` and is removed when the config entry is removed.

`model.py` validates raw readings and translates wall-clock timestamps using the
configured IANA timezone. Missing values stay invalid instead of becoming zero.
The filter merges the API's recent history with locally observed readings, keys
samples by sensor timestamp, and computes a median over the latest five distinct
readings by default. The bounded buffer contains at most 31 points. A tank or
timezone change resets the buffer before reseeding it.

`sensor.py` exposes the tank readings, remaining volume and Levelgas estimates.
The remaining volume uses the raw percentage and the effective capacity.
`binary_sensor.py` compares the raw level with the effective critical threshold.
Each valid local override takes effect using the cached reading. A missing or
invalid override falls back to its corresponding provider value. A successful
poll with a missing optional value gives the affected entity an `unknown` state.
A failed poll makes the tank entities `unavailable`. The critical-date forecast
retains the provider threshold as an attribute when only the date is missing.

The raw and smoothed tank levels, battery percentage, remaining volume, and
average daily consumption use measurement statistics. Forecasts are calendar
dates. The last reading is a timezone-aware timestamp.
The timestamp represents the device reading, never the polling time. Historical
points initialize smoothing and are not inserted into Recorder retroactively.

The integration is packaged for HACS/Marketplace as a single
`custom_components/levelgas` directory. It has no MQTT, add-on, phone, or external
runtime requirement. Account credentials, APKs, decompiled code and diagnostic
captures are excluded from Git and distribution archives.
