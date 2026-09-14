# AI-SecureTour: Complete Full-Stack Web Application Implementation Plan

AI-SecureTour is an AI + Cybersecurity Based Smart Tourist Safety & Intelligent Emergency Response System. This plan outlines the architecture, UI/UX design, and integration for the complete frontend application and full system delivery.

## Proposed Architecture & Design System

### 1. Technology Stack
- **Mobile App**: Flutter / Dart
- **Dashboard**: React
- **Backend**: FastAPI / Python
- **Database**: Supabase PostgreSQL
- **Geospatial**: PostGIS
- **Authentication**: Supabase Auth
- **Realtime**: Supabase Realtime
- **AI/ML**: Scikit-learn + XGBoost
- **Explainability**: SHAP
- **Maps**: OpenStreetMap / suitable map provider
- **Security**: RLS, RBAC, HTTPS, validation, rate limiting
- **Version Control**: Git + GitHub

---

## User Interface Modules

### 1. Navigation & Header
- Live System Status Indicator (`ONLINE` / `BACKEND CONNECTED`)
- Quick Switcher between 4 Core Operational Modes:
  1. **Tourist Companion** (Mobile & Desktop view for tourists)
  2. **First Responder / Operator Command Center** (Triage, Dispatch & Status workflow)
  3. **SOC Cyber Defense Dashboard** (Honeytoken Traps, Threat Scoring, GPS Integrity Audit)
  4. **AI & Geospatial Simulation Hub** (Live Telemetry simulator for safe walk, night danger zone, inactivity check-in, and GPS spoofing)

### 2. Tourist Companion Mode
- **Live Safety Gauge & Anomaly Monitor**: Real-time Safety Risk Score (0-100) with dynamic gradient ring and risk level badge (`SAFE`, `WARNING`, `HIGH`, `CRITICAL`).
- **Interactive Safe Navigation Map**: User pin, Safe Havens (Green), Monitored Corridors (Cyan), High Risk Zones (Amber/Red), and Heatmap overlay.
- **One-Tap SOS Panic Button**: Big animated button with 3-second abort countdown and granular privacy consent switches (Exact GPS, Medical History, Last Known Route).
- **Adaptive Check-In Card**: Appears dynamically when stationary or entering warning zones with a live response timer and Safe / Need Help triggers.
- **Group Mesh & Drift Warning**: Live distance tracker to group leader with out-of-bounds warning.
- **Multilingual AI Safety Assistant**: Floating interactive chatbot with quick prompts ("I am lost", "Find nearest police station", "Emergency help").

### 3. Operator Command Center
- **Live SOS Incident Triage Queue**: Cards filtered by priority (`HIGH_CONFIDENCE`, `VERIFICATION_REQUIRED`) and status (`NEW`, `ACKNOWLEDGED`, `RESPONDING`, `RESOLVED`).
- **Incident Inspector**: Emergency type, tourist name, contact, exact coordinates, device fingerprint trust score, GPS integrity score, and consented data.
- **Action Toolbar**: Assign Responder, add Operator Notes, transition status, and view recommended response protocol.

### 4. SOC Cyber Defense & GPS Integrity Dashboard
- **Security Risk Meter**: Live score incorporating failed logins, token abuses, and suspicious IPs.
- **Honeytoken Trap Monitor**: Table of decoy triggers, IP addresses, user agents, and automatic mitigation actions.
- **Decoy Test Trigger**: Buttons to simulate attacks on `/security/internal-debug-keys` and observe real-time rate limiter / blocker in action.
- **GPS Spoofing & Teleportation Log**: Audit trail of detected mock locations and speed violations.

### 5. Live Telemetry & Scenario Simulator
- **Preset Scenarios**:
  - *Scenario A: Normal Walk in Marina Beach Plaza (Safe)*
  - *Scenario B: Night Walking into Dark Alley / High Risk Zone (Triggers Warning/High Risk + SHAP explainability)*
  - *Scenario C: Prolonged Inactivity (Triggers Adaptive Check-In Prompt)*
  - *Scenario D: GPS Spoofing / Teleportation Attack (Triggers GPS Integrity Drop & SOC flag)*
  - *Scenario E: Trigger SOS with Full Medical & Location Consent*

---

## Verification Plan

### Automated & Unit Tests
- Backend test suite execution: `python -m pytest backend/tests/test_all_engines.py` (13 tests)
- Verification script: `python backend/tests/verify_manual.py`

### Manual & Interactive Verification
- Start Backend server on `http://127.0.0.1:8000` by running:
  `uvicorn app.main:app --reload` (from the backend directory)
- The frontend is served directly by the backend on `http://127.0.0.1:8000` (no npm required)
- Open application in browser at `http://127.0.0.1:8000`:
  - Test all 4 navigation modes
  - Test Live Telemetry simulation and observe AI Risk Gauge + SHAP factors update in real time
  - Trigger SOS and verify it appears instantly on the Operator Command Center via WebSocket
  - Transition SOS status in Command Center and confirm update
  - Test Honeytoken decoy trigger in SOC Dashboard
  - Chat with Multilingual AI Assistant in English, Tamil, and Hindi
