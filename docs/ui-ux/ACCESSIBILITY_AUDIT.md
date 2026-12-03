# Accessibility Audit (WCAG 2.2 AA)

- **Focus Indicators**: Global `:focus-visible` `2px solid #6E1E2B` outline in `index.css`.
- **Reduced Motion**: `@media (prefers-reduced-motion: reduce)` disables animations and transitions.
- **Semantic Landmarks & Roles**: `<aside aria-label="Primary Navigation">`, `<header>`, `<main>`, `role="alert"` for errors, `role="status"` / `aria-live="polite"` for toasts, `role="dialog"` / `aria-modal="true"` for modals.
- **Form Labels**: Explicit `htmlFor`/`id` bindings on authentication, workspace, and organization controls.
- **Non-Color Status**: `Badge` pairs semantic color with `CheckCircle2`, `AlertTriangle`, `XCircle`, or `Info` icons.
