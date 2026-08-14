import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  allowedDevOrigins: [
    "3000-cs-184062617409-default.cs-europe-west1-haha.cloudshell.dev",
    "8000-cs-184062617409-default.cs-europe-west1-haha.cloudshell.dev",
    "*.cloudshell.dev",
    "*.google.com",
    "localhost",
    "127.0.0.1"
  ],
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: "http://127.0.0.1:8000/api/:path*",
      },
      {
        source: "/health",
        destination: "http://127.0.0.1:8000/health",
      },
    ];
  },
};

export default nextConfig;
