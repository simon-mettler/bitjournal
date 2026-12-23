# Changelog

All notable changes to bitjournal are documented in this file.

## v0.1.8

### Added

- Option to add a note to an event. Note is displayed in the journal.
- While logging an event, signals already in the event are highlighted on the boards.
- Caching of boards

### Fixed

- Creating a board with an already existing name now warns the user

## v0.1.7

### Added

- New widget: Stacked bar chart with up to 5 signals
- Signal stats: hide, show and reorder the widgets of each signal's stats page
- Added a wheel based time picker instead of the number input for time fields

### Updated

- Wide widgets take up half of the dashboard's width on desktop
- Signal stats use the wide layout on desktop, and "Total" is hidden by default for average signals
- Exports from earlier versions can't be imported anymore
- Limit swipe-to-close on cards to only the drag handle at the top, to prevent accidental closing
- Toasts now appear at the top of the screen, so the draft bar stays free after a success message

## v0.1.6

### Added

- Data can now be exported and imported into another account running the same version of bitjournal.
- Added wide screen layout for use on desktop PC or tablet
- Added a new widget selector
- Locations: Add locations to events and manage all locations in one place.

### Updated

- Averages and totals are now calculated on the server (instead of client-side).
- Charts: lines for 'average' signals now connect across empty days
- Charts: averaged range signals use their configured range on the y-axis
- Charts: calculation of the 7-day rolling average updated (missing values, incomplete bins)

### Selfhoster Info

The location service requires some new environment variables. Check the new .env.example and update your variables.

## v0.1.5

### Updated

- Emails can now be sent via SMTP

## v0.1.4

### Updated

- PWA updates now happen automatically in the background
- Infos about the PWA install, version and service worker are now displayed under App > Settings

## v0.1.3

### Added

- Per-signal average weighting setting, used by the analytics charts when aggregating values.
- Clicking a signal in the journal opens its stats.
- Community files: `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` and `SECURITY.md`.
- Basic `pytest` setup with a first test for the analytics services.

### Fixed

- Saving an event now shows a loading state ("Saving…") and disables to prevent duplicate events on slow connections.
- Minor styling fixes on the board track view and tabs.
