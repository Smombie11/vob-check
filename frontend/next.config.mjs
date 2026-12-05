/** @type {import('next').NextConfig} */
import withPWA from "next-pwa";

const nextConfig = {
  // Standalone-Build für dynamische Next.js-Routen
  output: "standalone",
  reactStrictMode: true,
  images: { unoptimized: true },
  eslint: { ignoreDuringBuilds: true },
  typescript: { ignoreBuildErrors: true },
};

export default withPWA({
  dest: "public",
  register: true,
  skipWaiting: true,
  disable: process.env.NODE_ENV === "development",
})(nextConfig);
