import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CARVORA | AI Car Price Prediction",
  description:
    "AI-powered used car price prediction and vehicle valuation.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}