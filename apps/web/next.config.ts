import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // This app is the whole workspace, so ignore lockfiles in parent folders.
  turbopack: { root: import.meta.dirname },
};

export default nextConfig;
