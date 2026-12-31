# Physical Android Phone Test Checklist — AI-SecureTour (Task 5)

> **Safety Rule:** NEVER place a real call or send a real SMS to `112`, `100`, `101`, `108`, or any real emergency service during testing. Stop at the pre-filled dialer / SMS composer, or use a **personal test number** you provide.

**Device under test:** Physical Android phone *(status: **NOT TESTED** from sandbox — complete manually on device)*

## 1. Setup Before Testing
- [ ] Run backend locally on your PC: `uvicorn app.main:app --host 0.0.0.0 --port 8000` (from `backend/`).
- [ ] Connect Android phone on the same Wi-Fi (or via USB `adb reverse tcp:8000 tcp:8000`).
- [ ] Run app pointing at your dev server:
  ```powershell
  cd aisecuretour_mobile
  flutter run --dart-define=API_BASE_URL=http://<YOUR_PC_LAN_IP>:8000
  ```
- [ ] Record phone model, Android version, and starting battery `%`: `_______________`

## 2. Airplane-Mode SOS & Retry Test
- [ ] Sign in with a test **TOURIST** account.
- [ ] Enable **Airplane Mode** (turn off Wi-Fi and mobile data).
- [ ] Trigger a **DEMO** SOS (`is_demo: true`).
- [ ] Verify the app does **NOT** show `"Sent"` while offline — it must show `"Not delivered"` (or offline error).
- [ ] Verify the app offers **Call 112** and **prefilled SMS** fallback buttons.
- [ ] Turn **Airplane Mode OFF** and retry / reconnect.
- [ ] Verify duplicate retries with the same `Idempotency-Key` create **exactly 1 record** on the backend/dashboard.
- [ ] Verify `"Sent"` is shown **only after** receiving HTTP `200`/`201` from FastAPI.

## 3. Offline Fallback Safety Test (Dialer / SMS)
- [ ] While offline, tap the **Call 112** button → confirm it opens the Android dialer **pre-filled** with `112`. **STOP — do NOT press Call.**
- [ ] Tap the **SMS fallback** button → confirm it opens the SMS composer with pre-filled emergency text and approximate location (or test number if configured). **STOP — do NOT send to any real emergency number.**
- [ ] Open the offline info screen (`GET /features/offline-info?language=en`) and verify emergency numbers (`112`, `108`, `100`, `101`) and academic prototype disclaimer are visible.

## 4. FCM Push Notification Test
- [ ] **Current status:** **DRY RUN ONLY** (backend logs notifications into `notification_outbox` with `delivery_state: "QUEUED_DRY_RUN"` and **no** coordinates).
- [ ] Verify after triggering a DEMO SOS that `notification_outbox` records `NEW_SOS` with `is_demo: true`.
- [ ] *(Only after configuring a real Firebase project later)*: close/background the app, transition the DEMO SOS status on the dashboard (`ACKNOWLEDGED` → `RESPONDING` → `RESOLVED`), and verify the phone receives each push alert.

## 5. Location Tracking & Battery Use Test
- [ ] Grant foreground location permission and verify the map centers on your location.
- [ ] Record start time and start battery `%`: `_____ / _____%`
- [ ] Walk a short 10–15 minute controlled route (with consent if anyone else is involved).
- [ ] Record end time and end battery `%`: `_____ / _____%`
- [ ] Report measured drain: `_____% over _____ min`
- [ ] Revoke location consent (`POST /location/consent` with `exact_location_granted: false`) and verify `/location/ingest` returns `403`.

## 6. Six-Language Rendering Check
- [ ] Switch language across `en`, `ta`, `hi`, `te`, `ml`, `kn` and confirm no clipped/overflowing text on key safety screens.
- [ ] Note any script/font rendering glitches for the native-speaker review sheet (`docs/TRANSLATIONS_REVIEW.md`).

## Results Log (Fill In After Device Run)
| Test Section | Pass / Fail / Not Tested | Notes / Evidence |
|---|---|---|
| Airplane-mode SOS & retry | **NOT TESTED** | |
| Offline Call 112 / SMS pre-fill (no real call) | **NOT TESTED** | |
| FCM push (dry run vs live) | **DRY RUN ONLY** | Backend outbox verified by `test_m2_outbox_records_demo_alert_without_coordinates` |
| Battery drain measurement | **NOT TESTED** | |
| 6-language UI rendering | **NOT TESTED** | |
