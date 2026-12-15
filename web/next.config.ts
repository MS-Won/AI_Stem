import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  partialPrefetching: true,
  // 루트 레이아웃을 (ko)·en 두 개로 나눠(html lang) 공통 404는 app/global-not-found.tsx가 맡는다.
  experimental: { globalNotFound: true },
  // 쇼츠 설명의 링크는 누를 수 없어서 사람이 주소를 직접 친다. 짧은 주소로 받아 utm을 붙여 유입 경로를 남긴다.
  async redirects() {
    return [
      {
        source: "/yt",
        destination: "/?utm_source=youtube&utm_medium=shorts&utm_campaign=beta",
        permanent: false,
      },
      {
        source: "/ywd",
        destination: "/wedding?utm_source=youtube&utm_medium=shorts&utm_campaign=wedding",
        permanent: false,
      },
    ];
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
