const base = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
const upstream = new URL(base);
if (upstream.hostname === "localhost") upstream.hostname = "127.0.0.1";

export default {
  experimental: {
    // Let the agent finish its provider calls and retries before the proxy closes.
    proxyTimeout: 205_000,
  },
  async rewrites() {
    return [{
      source: "/backend-api/:path*",
      destination: `${upstream.href.replace(/\/$/, "")}/api/v1/:path*`,
    }];
  },
};
