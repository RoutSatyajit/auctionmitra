import Link from "next/link";

import { getDict } from "@/lib/i18n";

export default function NotFound() {
  const t = getDict();
  return (
    <div className="flex flex-col items-center gap-4 py-16 text-center">
      <p className="text-slate-600">{t.notFound}</p>
      <Link href="/search" className="rounded-md bg-brand-600 px-4 py-2 text-white">{t.back}</Link>
    </div>
  );
}
