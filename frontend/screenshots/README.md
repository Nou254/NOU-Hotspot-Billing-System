# Screenshot evidence

540 deterministic images: 135 screens (91 routes + 44 named states) × 2 themes
(light, dark) × 2 breakpoints (1440×900, 390×844).

## Run

```bash
make dev          # terminal 1 — API, mocks and the five frontends
make screenshots  # terminal 2
```

Output:

Output:

```
docs/screenshots/output/
  light/desktop/*.png
  light/mobile/*.png
  dark/desktop/*.png
  dark/mobile/*.png
  index.html        # gallery, one card per screen with all four variants
  manifest.json     # every capture with status, size and sha256
```

The capture aborts if any frontend is not listening, and the gallery builder
exits non-zero unless exactly 540 images exist.

## Determinism

- Tenants are fixed to `safarinet`; demo identifiers replace dynamic segments.
- Theme is forced through both `color-scheme` and `data-theme`, and persisted in
  `localStorage` before the first paint of subsequent navigations.
- Animations, transitions and caret are disabled; `reducedMotion: reduce`.
- Seeded data is UUID-v5 deterministic, so dates and ids do not drift between
  runs.

## Named states

Each of the 44 states is captured on its host route with `?state=<id>`. The
frontends currently render the base route; state-specific visual variants are
tracked in D02 and will replace these captures as they land. The manifest marks
every state, so this is visible rather than implied.

## Missing routes

Two public routes (`/login`, `/privacy`) have no page in the scaffold. Their
captures are recorded with the HTTP status in `manifest.json` and flagged in the
gallery. Nothing is silently skipped.

## Visual regression

`.github/workflows/screenshots.yml` compares each image's SHA-256 with the
baseline from the latest `main` run and fails when more than 0.1% of images
change (one image out of 540).
