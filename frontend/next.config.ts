import type { NextConfig } from "next";

const rawBackendUrl = process.env.BACKEND_INTERNAL_URL?.trim();
if (process.env.NODE_ENV === "production" && !rawBackendUrl) {
  console.warn(
    "[LibraFlow] BACKEND_INTERNAL_URL is not set in production; defaulting rewrite destination to http://127.0.0.1:8000."
  );
}
const backendOrigin = (rawBackendUrl || "http://127.0.0.1:8000").replace(/\/+$/, "");

const connectSources = ["'self'", "http://127.0.0.1:8000", "http://localhost:8000"];
const publicApiUrl = process.env.NEXT_PUBLIC_API_URL?.trim();
if (publicApiUrl) {
  try {
    const origin = new URL(publicApiUrl).origin;
    if (origin && !connectSources.includes(origin)) {
      connectSources.push(origin);
    }
  } catch {
    // ignore malformed NEXT_PUBLIC_API_URL
  }
}

const APP_CSP = [
  "default-src 'self'",
  "script-src 'self' 'unsafe-inline'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  `connect-src ${connectSources.join(" ")}`,
  "frame-src 'self'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
].join("; ");

const SIMULATOR_CSP = [
  "default-src 'none'",
  "script-src 'self' 'unsafe-inline'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  "connect-src 'none'",
  "frame-ancestors 'self'",
  "base-uri 'none'",
  "form-action 'none'",
].join("; ");

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  output: "standalone",
  async headers() {
    return [
      {
        source: "/simulator-3d.html",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "Content-Security-Policy", value: SIMULATOR_CSP },
        ],
      },
      {
        source: "/((?!simulator-3d\\.html).*)",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
          { key: "Content-Security-Policy", value: APP_CSP },
        ],
      },
    ];
  },
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${backendOrigin}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
