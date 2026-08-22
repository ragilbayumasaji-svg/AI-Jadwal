import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FitStyle Butler",
  description: "Asisten gaya pribadi kamu — outfit & reminder jadwal",
  manifest: "/manifest.json",
  themeColor: "#1B1E24",
  appleWebApp: {
    capable: true,
    statusBarStyle: "black-translucent",
    title: "FitStyle Butler",
  },
};

export const viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="id">
      <head>
        <link rel="apple-touch-icon" href="/icons/icon-192.png" />
      </head>
      <body>{children}</body>
    </html>
  );
}
