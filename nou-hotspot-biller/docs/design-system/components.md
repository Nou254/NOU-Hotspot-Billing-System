# Components

Every shared component lives in `packages/ui/src/components/` and references semantic tokens only (R2.1, R5.1, R5.2). Every component has default, hover, focus, active, disabled, loading, error, and selected states where applicable (R5.4), a keyboard path (R5.5), an axe-core clean story in both themes (R5.3, R5.6), and the empty/loading/error treatment for any list or table (R5.11, R5.12).

Touch targets: 48×48px subscriber portals, 40×40px admin with 44×44px for destructive and navigation actions (R5.7). Destructive actions use the danger variant and require confirmation (R5.8, R5.9).
