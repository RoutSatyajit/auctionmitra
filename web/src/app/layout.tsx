import type { Metadata, Viewport } from "next";

import Header from "@/components/Header";
import { getDict, getLang } from "@/lib/i18n";

import "./globals.css";

export const metadata: Metadata = {
  title: { default: "AuctionMitra – Bank auctions across India", template: "%s | AuctionMitra" },
  description:
    "Find bank auctions of flats, houses, land, shops, cars and bikes across India. Search by city, price and distance.",
  manifest: "/manifest.webmanifest",
};

export const viewport: Viewport = { themeColor: "#1d5fd6", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const lang = getLang();
  const t = getDict(lang);
  return (
    <html lang={lang}>
      <body className="flex min-h-screen flex-col">
        <Header />
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">{children}</main>
        <footer className="border-t border-slate-200 bg-white">
          <div className="mx-auto max-w-6xl px-4 py-4 text-xs text-slate-500">
            {t.sourceNote}. AuctionMitra does not run auctions or take bids. Verify every detail with the bank.
          </div>
        </footer>
      </body>
    </html>
  );
}
