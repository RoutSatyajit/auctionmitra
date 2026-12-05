import type { Metadata } from "next";

import { getDict } from "@/lib/i18n";

export const metadata: Metadata = { title: "How to bid in a bank auction" };

export default function HowToBidPage() {
  const t = getDict();
  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="mb-6 text-2xl font-semibold">{t.howToBid}</h1>
      <ol className="flex flex-col gap-4">
        {t.howToBidSteps.map(([title, body], i) => (
          <li key={title} className="flex gap-4 rounded-xl border border-slate-200 bg-white p-4">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-600 font-semibold text-white">{i + 1}</span>
            <div>
              <h2 className="font-medium">{title}</h2>
              <p className="text-sm text-slate-600">{body}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
