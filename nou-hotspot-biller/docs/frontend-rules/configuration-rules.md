# Frontend Configuration Rules

The numbered rules R1.1–R15.6 are the build's contract. The normative text lives in the Phase 0 frontend rulebook (Parts 1–15). The enforcement is the CI gate set:

| Gate | Tool |
|---|---|
| Lint, typecheck | ESLint, Prettier, `tsc --noEmit` |
| Token linter | `packages/ui/scripts/check-tokens.ts` |
| Contrast, both themes | `packages/ui/scripts/check-contrast.ts` |
| Accessibility | Storybook a11y / axe-core |
| Visual regression | Chromatic |
| Bundle size | `size-limit` (captive < 75KB) |
| Screen inventory | `packages/ui/scripts/check-screen-count.ts` |
| Theme attribute | Playwright (`data-theme` never `system`/null) |

Prohibitions P14.1–P14.15 are merge blockers.
