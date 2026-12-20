# Mobile rules

- Use React 18, Vite, plain JavaScript (ES2022), Tailwind CSS, and Capacitor for Android.
- JavaScript with ESLint passing, JSDoc on API functions, no unused variables.
- Keep `mobile/` independent of `backend/`; communicate only over the REST API documented in `docs/API.md`.
- All user-visible text uses `react-i18next` keys with English (`en`) and Telugu (`te`) values.
- Read the API base URL from environment config (`VITE_API_BASE_URL`). Enforce HTTPS in production builds; never store secrets in the app.
- Touch targets at least 48 dp; support text scaling; never use color alone for risk levels.
- Handle loading, empty, error, offline, and server-waking states on every screen.
