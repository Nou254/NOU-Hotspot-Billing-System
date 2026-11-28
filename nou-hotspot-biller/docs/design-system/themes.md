# Themes

Two themes, permanently (R1.1). No third theme, no tenant colour, no environment colour.

| Token group | Light | Dark |
|---|---|---|
| Page background | `#F8FAFC` | `#101010` |
| Raised surface | `#FFFFFF` | `#1A1A1A` |
| Sunken surface | `#F1F5F9` | `#0A0A0A` |
| Text primary | `#0F172A` | `#F5F5F5` |
| Interactive default | `#087EAD` | `#D6B45C` |
| Interactive hover | `#066B93` | `#E6C66F` |
| Focus ring | `#087EAD` | `#E6C66F` |

Semantic families never vary by theme (R2.6): success = emerald, warning = amber, danger = rose, info = Ocean Blue in light and Gold in dark. Dark feedback backgrounds are `rgba(family-400, 0.15)` over `#101010`, never the light `-50` pastels (R2.9).

The `data-theme` attribute only ever holds `light` or `dark` (R1.4). The captive portal sets no attribute and resolves via `prefers-color-scheme` (R1.5).
