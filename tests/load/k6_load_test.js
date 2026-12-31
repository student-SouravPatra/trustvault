import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "15s", target: 20 },
    { duration: "30s", target: 50 },
    { duration: "15s", target: 0 },
  ],
  thresholds: {
    http_req_duration: ["p(95)<400"],
    http_req_failed: ["rate<0.02"],
  },
};

const BASE = __ENV.API_URL || "http://localhost:8000";

export default function () {
  const health = http.get(`${BASE}/health`);
  check(health, { "health 200": (r) => r.status === 200 });

  const quote = http.get(`${BASE}/api/v1/transfers/quote?corridor=AED-INR&amount_source=500`);
  check(quote, { "quote 200": (r) => r.status === 200 });

  const dp = http.get(`${BASE}/api/v1/admin/ngo/dp-stats`);
  check(dp, { "dp-stats 200": (r) => r.status === 200 });

  const verify = http.get(`${BASE}/api/v1/verify/0x${"0".repeat(64)}`);
  check(verify, { "verify 200": (r) => r.status === 200 });

  sleep(0.5);
}
