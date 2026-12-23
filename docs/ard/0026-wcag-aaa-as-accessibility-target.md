# ARD-0026: WCAG 2.2 level AAA as the accessibility target

## Status
Accepted

## Date
2026-12-23

## Context
Text, dropdowns and form fields in the Angular client were hard to read on top of photos. A session ended after 30 minutes without a warning, and entered text was lost. A clear target is needed that can be measured and that applies to new views as well.

## Decision
The Angular client is built to meet WCAG 2.2 level A, AA and AAA. In practice:

- **Contrast:** text has at least 7:1 against its background, and large text at least 4.5:1, in both themes (1.4.6).
- **Targets and focus:** controls are at least 44 × 44 px (2.5.5), and keyboard focus has a 3 px ring (2.4.13).
- **Structure:** every page has its own title, one main heading, section headings, a skip link, and breadcrumbs on detail pages (2.4.2, 2.4.8, 2.4.10).
- **Forms:** submit buttons are always active. Submitting an incomplete form shows a message at each field and moves focus to the first one (3.3.1, 3.3.3).
- **Confirmation:** actions that cannot be undone ask first (3.3.6).
- **Session:** a dialog appears two minutes before the session ends. Entering the password extends it, and entered text is kept (2.2.1, 2.2.5, 2.2.6).
- **Messages:** error messages stay until they are dismissed (2.2.3).
- **Language:** a help page explains words, abbreviations and statuses (3.1.3, 3.1.4, 3.3.5).

## Alternatives considered
- **Level AAA for the whole client** — chosen; best readability, and the requirements fit a tool that is used for a full working day.
- **Level AA** — rejected; the common legal level, but 4.5:1 contrast over photos was too weak in use.
- **AAA only in a separate high-contrast theme** — rejected; the default view would stay hard to read, and two designs would need to be maintained.

## Consequences
- The glass is denser than in ARD-0025, so the photos are less prominent.
- Controls and rows are larger, so less fits on one screen, and the incident table scrolls sideways.
- A new colour or photo has to be measured against 7:1 in both themes.
- Automated checks cover only part of WCAG. Plain language and screen reader use have to be reviewed by people, and that review has not been done yet. The target is therefore not a claim of certified conformance.
