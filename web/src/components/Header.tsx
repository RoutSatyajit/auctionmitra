import Link from "next/link";

import { getDict, getLang } from "@/lib/i18n";

import LanguageToggle from "./LanguageToggle";

export default function Header() {
  const lang = getLang();
  const t = getDict(lang);
  return (
    <header className="bg-brand-700 text-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
        <Link href="/" className="text-xl font-semibold tracking-tight">
          AuctionMitra
        </Link>
        <nav className="flex items-center gap-4 text-sm">
          <Link href="/search" className="hover:underline">
            {t.search}
          </Link>
          <Link href="/how-to-bid" className="hover:underline">
            {t.howToBid}
          </Link>
          <LanguageToggle lang={lang} label={t.language} />
        </nav>
      </div>
    </header>
  );
}
