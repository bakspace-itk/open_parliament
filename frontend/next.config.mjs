/** @type {import('next').NextConfig} */
const nextConfig = {
  env: {
    OP_API_BASE: process.env.OP_API_BASE ?? "http://localhost:8000",
  },
};

export default nextConfig;
