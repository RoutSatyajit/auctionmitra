import Link from "next/link";

import ListingCard from "@/components/ListingCard";
import NearMeButton from "@/components/NearMeButton";
import { api } from "@/lib/api";
import { getDict, getLang } from "@/lib/i18n";
import { assetLabel } from "@/lib/labels";

export const dynamic = "force-dynamic";

const chip = "rounded-full border border-white/50 px-3 py-1 text-sm text-white hover:bg-white/10";

export default async function HomePage() {
  const lang = getLang();
  const t = getDict(lang);

  const data = await Promise.all([
    api.stats(),
    api.search(new URLSearchParams({ sort: "date", limit: "6" })),
  ]).catch(() => null);
  if (!data) return <p className="rounded-lg bg-red-50 p-4 text-red-700">{t.apiDown}</p>;
  const [stats, upcoming] = data;

  return (
    <div className="flex flex-col gap-10">
      <section className="rounded-2xl bg-brand-700 px-6 py-10 text-white">
        <h1 className="max-w-2xl text-2xl font-semibold sm:text-3xl">{t.tagline}</h1>
        <form action="/search" className="mt-6 flex max-w-2xl gap-2">
          <input
            name="q"
            placeholder={t.searchPlaceholder}
            className="flex-1 rounded-lg px-4 py-3 text-slate-900"
            aria-label={t.search}
          />
          <button className="rounded-lg bg-amber-400 px-5 py-3 font-medium text-slate-900 hover:bg-amber-300">
            {t.search}
          </button>
        </form>
        <div className="mt-4 flex flex-wrap gap-2">
          <NearMeButton label={t.nearMe} className={chip} />
          <Link href="/search?asset_type=residential" className={chip}>{t.flats}</Link>
          <Link href="/search?asset_type=car" className={chip}>{t.cars}</Link>
          <Link href="/search?max_price=1000000" className={chip}>{t.under10L}</Link>
        </div>
        <p className="mt-6 text-sm text-white/80">
          <strong className="text-white">{stats.total_active}</strong> {t.activeAuctions} ·{" "}
          <strong className="text-white">{stats.auctions_next_7_days}</strong> {t.thisWeek}
        </p>
      </section>

      <section>
        <div className="mb-3 flex items-baseline justify-between">
          <h2 className="text-lg font-semibold">{t.sortDate}</h2>
          <Link href="/search" className="text-sm text-brand-600 hover:underline">{t.search} →</Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {upcoming.items.map((item) => (
            <ListingCard key={item.id} item={item} t={t} lang={lang} />
          ))}
        </div>
      </section>

      <section className="grid gap-6 md:grid-cols-2">
        <div>
          <h2 className="mb-3 text-lg font-semibold">{t.byState}</h2>
          <ul className="divide-y divide-slate-200 rounded-xl border border-slate-200 bg-white">
            {stats.by_state.map((s) => (
              <li key={s.value}>
                <Link href={`/search?state=${encodeURIComponent(s.value)}`} className="flex justify-between px-4 py-2 hover:bg-slate-50">
                  <span>{s.label}</span>
                  <span className="text-slate-500">{s.count}</span>
                </Link>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className="mb-3 text-lg font-semibold">{t.byType}</h2>
          <div className="flex flex-wrap gap-2">
            {stats.by_asset_type.map((a) => (
              <Link
                key={a.value}
                href={`/search?asset_type=${a.value}`}
                className="rounded-full border border-slate-300 bg-white px-3 py-1.5 text-sm hover:border-brand-600"
              >
                {assetLabel(a.value, lang)} <span className="text-slate-500">({a.count})</span>
              </Link>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
