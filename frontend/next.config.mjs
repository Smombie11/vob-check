/** @type {import('next').NextConfig} */
const nextConfig = {
  // Standalone: erzeugt einen minimalen Node.js-Server
  // (Kann in die .exe eingebettet werden)
  output: "standalone",
  reactStrictMode: true,
  images: { unoptimized: true },
  eslint: { ignoreDuringBuilds: true },
  typescript: { ignoreBuildErrors: true },
};

export default nextConfig;
