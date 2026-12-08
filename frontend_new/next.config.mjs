const origin = process.env.NOVA_API_ORIGIN || "http://127.0.0.1:8000";
export default {
  experimental: { proxyTimeout: 205000 },
  async rewrites() {
    return [{source: "/backend/:path*", destination: origin.replace(/\/$/, "") + "/api/v1/:path*"}];
  },
};
