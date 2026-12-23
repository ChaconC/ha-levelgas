# Changelog

## 1.1.1 (2026-12-23)

- Restore current tank readings by switching to the API used by Levelgas Android 9.5.2. The previous endpoint continued to return older readings even when requests succeeded.

## 1.1.0 (2026-12-01)

- Show remaining gas volume and alert when the raw level reaches or falls below the critical threshold.
- Use Levelgas tank capacity and threshold by default, with per-tank overrides in Home Assistant. Capacity accepts liters or US gallons.
- Expose the daily consumption estimate and the projected critical and empty dates supplied by Levelgas.

## 1.0.4 (2026-11-17)

- Retry temporary login failures and malformed service responses during session renewal. Explicit authentication rejections still open a Home Assistant repair.
- Preserve newer smoothing samples when Levelgas replays an older reading, and deduplicate readings restored during the daylight-saving fallback.
- Skip inactive tanks during setup and show a validation error for malformed timezone names in options.

## 1.0.3 (2026-11-04)

- Resolve the sensor timezone asynchronously during setup and reuse it for readings and smoothing, avoiding timezone database reads on Home Assistant's event loop.
- Preserve existing smoothing history and timezone-change reseeding behavior.

## 1.0.2 (2026-11-04)

- Declare Mexico as the supported country for HACS and Marketplace catalog submission.

## 1.0.1 (2026-10-31)

First public release.

- Publish the native Levelgas integration with a manual-install ZIP and HACS support.
- Add English and Mexican Spanish setup guides with clearer sensor and smoothing documentation.
- Fix test discovery and require lint, tests, HACS validation, and hassfest before merging.
- Update GitHub Actions dependencies for validation and release packaging.

## 1.0.0 (unreleased)

- Native Levelgas account setup, tank selection and reauthentication.
- Raw tank percentage, battery, reading timestamp and median-smoothed level.
- Two-hour polling by default, with configurable interval and timezone.
- Persistent smoothing history seeded from the API and deduplicated by sensor time.
- HACS and Home Assistant Marketplace custom-repository packaging.
