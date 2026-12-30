// k6 Load Test Script — AI-SecureTour (M8)
// Simulates 100+ concurrent tourists and simultaneous DEMO SOS bursts.
// SAFETY: Targets localhost/dev ONLY and sets is_demo: true on every SOS.
// Run: k6 run -e BASE_URL=http://127.0.0.1:8000 -e BEARER_TOKEN=<dev_token> tests/load/k6_sos_load.js

import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  scenarios: {
    concurrent_tourists: {
      executor: "ramping-vus",
      startVUs: 10,
      stages: [
        { duration: "15s", target: 50 },
        { duration: "30s", target: 100 },
        { duration: "15s", target: 0 },
      ],
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.02"],
    http_req_duration: ["p(95)<800"],
  },
};

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8000";
const TOKEN = __ENV.BEARER_TOKEN || "";

export default function () {
  const headers = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${TOKEN}`,
  };

  // 1. Health check
  const healthRes = http.get(`${BASE_URL}/health`);
  check(healthRes, { "health 200": (r) => r.status === 200 });

  // 2. Offline info check (6-language safe endpoint)
  const infoRes = http.get(`${BASE_URL}/features/offline-info?language=en`);
  check(infoRes, { "offline-info 200": (r) => r.status === 200 });

  // 3. Simulated DEMO SOS burst (only when a dev token is provided)
  if (TOKEN) {
    const idemKey = `k6-${__VU}-${__ITER}`;
    const sosRes = http.post(
      `${BASE_URL}/emergency/sos`,
      JSON.stringify({
        latitude: 13.06,
        longitude: 80.25,
        is_demo: true,
      }),
      { headers: { ...headers, "Idempotency-Key": idemKey } }
    );
    check(sosRes, {
      "sos accepted": (r) => r.status === 201 || r.status === 200,
    });
  }

  sleep(0.5);
}
