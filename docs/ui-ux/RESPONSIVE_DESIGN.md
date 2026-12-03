# Responsive Design

- **Desktop (`>= 1024px`)**: Persistent collapsible left sidebar (`w-64` expanded, `w-16` collapsed) + fluid main content canvas.
- **Tablet & Mobile (`< 1024px`)**: Off-canvas slide-over navigation drawer triggered via header menu button with backdrop overlay; responsive metric strips (`grid-cols-1 sm:grid-cols-2 lg:grid-cols-4`) and horizontally scrollable data tables (`overflow-x-auto`).
- **Verified**: Zero horizontal overflow (`scrollWidth <= innerWidth`) on `1440x900` desktop and `390x844` mobile viewports in Playwright Chromium.
