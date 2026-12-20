# DigiLEx Test Plan and Evaluation Log

> **Status:** Phase 0 skeleton. Detailed test cases, evaluation scripts, usability templates, and measured results will be added in Phase 7a (PRD Prompt 12).

## Phase 0 Checks

| Area | Check | Command |
| --- | --- | --- |
| Backend lint | Ruff lint passes | `cd backend && ruff check .` |
| Backend tests | Health endpoint and error shape tests pass | `cd backend && pytest` |
| Mobile lint | ESLint (React + Hooks rules) passes | `cd mobile && npm run lint` |
| Mobile build | Vite production bundle succeeds | `cd mobile && npm run build` |
| Android APK | Debug APK builds via CI (`build-apk.yml`) | `cd mobile/android && ./gradlew assembleDebug` |

## Evaluation Results (PRD Section 11)

To be recorded as features are implemented and evaluated.
