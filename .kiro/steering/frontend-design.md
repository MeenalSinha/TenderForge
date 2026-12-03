---
inclusion: always
---

# TenderForge — Frontend Design Steering

## Design system
- Dark navy/slate enterprise palette established in `tailwind.config.js` and `index.css`. Do not introduce new colour tokens without a documented reason.
- Consistent border radius scale (`rounded-lg`, `rounded-xl`), spacing on the 4px grid, `font-medium` for labels, `text-sm` for data density.
- No emoji anywhere in the UI. Icons come from `lucide-react` only.
- Typography: system font stack; clear hierarchy between view titles, section headings, and data labels.

## Layout and navigation
- Modular navigation with a persistent left rail (collapsible to a mobile drawer below `md`).
- Each of the 30 views is a self-contained component under `frontend/src/components/views/`, sharing layout primitives from `components/common/` and `components/layout/`.
- Responsive: two-column grids collapse to stacked below `lg`; tables scroll horizontally rather than clipping.

## Data-driven interfaces
- Every list, dashboard metric, and status shown must originate from an authenticated API response. No fabricated production data in components.
- Empty state: a clear message plus the action that populates it (e.g. "No documents yet — upload the first tender notice").
- Loading state: skeletons or spinners, never blank content or layout shift.
- Error state: human-readable message with the option to retry; never raw JSON dumps.

## Accessibility
- Interactive elements must be reachable and operable by keyboard; visible focus states.
- Icon-only buttons require `aria-label`.
- Colour is never the only signal for state (pair status pills with text).
- Form labels are programmatically associated with inputs.

## Reusable components
- Build shared primitives (table, status pill, modal, form field) in `components/common/` rather than duplicating in views.
- Prop-driven variants; no copy-pasted variant classes across views.
- Form validation is reusable and consistent (required, format, length) with inline error messages.

## API and state conventions
- All requests through `frontend/src/api/client.ts` with typed responses from `frontend/src/types/`.
- No direct `fetch` in components; no direct database access from the frontend (there is none, and none may be added).
- Authentication state lives in `App.tsx` from `/auth/me`; view visibility follows the role, while the server remains the enforcement authority.
- Feedback for important actions: success/failure notification, not silence. (A global notification system is a Phase 2 item — TD-24.)

## Performance
- Production build stays under 500 KB gzipped for the JS bundle (currently 90 KB — ample headroom).
- Lists over ~50 items paginate; do not render unbounded lists.
