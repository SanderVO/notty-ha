# Changelog

All notable changes to this integration are listed here. The release workflow
publishes the matching section as the GitHub release body, so keep the headings
in the form `## [x.y.z] - YYYY-MM-DD`.

## [Unreleased]

## [1.0.4] - 2026-11-27

### Fixed

- Pet "Visits today" and "Time in box today" are now counted for your own day
  instead of the vendor's day, which starts at 17:00 CET and could leave the
  counter at 0 all evening
- Pet "Last visit" timestamps are shown in your local time zone
- Entities derived from the vendor's daily counters now state their source, so
  it is clear when a value still follows the vendor's midnight

## [1.0.3] - 2026-11-27

### Added

- Pet entities: weight, weight yesterday, weight change, visits today and
  yesterday, time in box, sex, age, birthday, collar id, memo text, last visit
- Litter box buttons: Clean now, Empty litter, Level litter, Reset litter
  reminder, Reset waste bag reminder, Horizontal calibration
- Schedule entries as switches (one per plan), Shared-with count, Events today
- Litter lifespan and waste bag cycle numbers, with the vendor's valid ranges
- Firmware update entity per device
- Pets can be added, edited and removed from Home Assistant

### Fixed

- Login now requests the verification code automatically; the app is no longer
  needed and no longer has to be logged out
- Event times stamped in the vendor's timezone (Asia/Shanghai) are converted to
  your local time instead of appearing in the future
- Pet visits today/yesterday and time in box are counted for *your* day instead
  of the vendor's, which starts at 17:00 CET
- Reminders can now be disabled (enable `1`, disable `2`, update `3`)
- Cleaning modes corrected to Auto / Scheduled / Soft stool
- Panel lock, auto-clean delay and schedule toggles sent the wrong field names
- Pet birthday is plain text; the memo entity shows its content instead of a
  count

## [1.0.2] - 2026-11-27

- Initial published release

## [1.0.1] - 2026-11-27

- Initial published release

## [1.0.0] - 2026-11-27

- Initial published release
