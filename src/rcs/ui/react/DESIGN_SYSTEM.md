# RoboCare Sentinel UI — design system

The React workspace shell is the first integrated consumer of this system. The existing business workflows and DOM contracts remain in place while screens are migrated incrementally.

## Foundations

- **Brand:** deep navy surfaces with a restrained teal action color.
- **Canvas and surfaces:** cool neutral page canvas, white cards, subtle dividers.
- **Typography:** native system sans-serif stack; no remote font or runtime asset request.
- **Spacing:** 4 px base scale (`--rcs-space-*`).
- **Shape:** 8 / 12 / 18 / 24 px radius scale.
- **Elevation:** three restrained shadow levels.
- **Motion:** 160 ms transitions, disabled when reduced motion is requested.

## React primitives

- `Button`: primary, secondary, and ghost action variants.
- `Badge`: semantic tone and optional status dot.
- `Card`: reusable surface wrapper.
- `Icon`: small inline SVG symbols, no icon CDN.
- `CommandBar`: module search, active-context label, keyboard shortcut, and environment badge.

## Interaction contract

- Navigation continues through the existing role-filtered module links. React reads the links after the server-authorized workspace becomes available; it never creates or grants access to a module.
- `Ctrl/Cmd + K` focuses module search. Arrow keys move through results, Enter navigates, Escape closes suggestions.
- Existing API calls, server-side role checks, authentication, session handling, and business actions remain owned by the current application.
- No remote scripts, fonts, telemetry, or UI assets are loaded.

## Accessibility and responsive rules

- Visible keyboard focus, semantic labels, combobox/listbox roles, and reduced-motion support.
- Sidebar becomes a compact two-column module grid on narrow screens.
- Content cards and KPI grids collapse without horizontal page overflow; wide data tables retain their own scroll container.
- Light and dark themes share the same semantic tokens and contrast hierarchy.

## Build and preview

```bash
npm install --no-audit --no-fund
npm run build:ui
python scripts/run_rcs_mvp.py
```

Vite writes the local bundle to `src/rcs/ui/dist/`. The Render start script refuses to start if the bundle is missing. Update the Render build command explicitly after this PR is reviewed and merged into the configured deployment branch.


## Architecture boundary and integration decision

The intended integration is an incremental React presentation layer over the existing RoboCare application, not a second application or a replacement for its backend.

- The existing Python API remains the only owner of authentication, sessions, role authorization, data access, and business actions.
- React may render navigation and migrate screens behind explicit mount points. It must not infer permissions from client state or create routes/actions that bypass server checks.
- Legacy DOM workflows remain the compatibility baseline until each screen has a React replacement with equivalent role coverage, keyboard/screen-reader behavior, and regression tests.
- The UI consolidation in PR #86 remains the functional reference. This PR (#85) supplies the reusable React/Vite shell and design-system primitives. Shared files (demo_roles.html, demo_roles.js, demo_api.py) must be reconciled deliberately when the branches converge; neither branch should overwrite the other's work.
- No Render build-command change, deployment, or public exposure is authorized by this PR.

**Status:** architecture proposal pending product/technical ratification and independent review of the converged branch. Green checks on the two separate heads do not establish that the combined branch is conflict-free or regression-free.
