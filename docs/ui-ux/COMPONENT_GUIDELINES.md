# Reusable Component Guidelines

All shared UI primitives live in `frontend/src/components/ui/`:
- `Button` (`Button.tsx`): Variants `primary` (burgundy), `secondary`, `ghost`, `danger`; sizes `sm`, `md`, `lg`; built-in loading spinner and `focus-visible` burgundy ring.
- `Badge` (`Badge.tsx`): Semantic tones (`success`, `warning`, `error`, `info`, `neutral`, `burgundy`) paired with Lucide status icons so status never relies solely on color.
- `SectionHeader`, `EmptyState`, `LoadingState`, `ErrorState`, `Modal` (`States.tsx`): Standardized page headers, accessible `role="alert"` error banners with retry, `role="dialog"` modals, and clean empty states.
- `ToastProvider` (`ToastProvider.tsx`): `aria-live="polite"` semantic toast notifications.
- `ErrorBoundary` (`ErrorBoundary.tsx`): Light-theme error recovery boundary.
