
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Sastri Guruji | Vedic Astrology & Guidance",
  description:
    "Connect with experienced Gurujis for Vedic astrology consultations and personal guidance.",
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
