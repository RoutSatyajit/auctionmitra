import type { Metadata } from "next";
import Link from "next/link";

import ListingCard from "@/components/ListingCard";
import MapViewLazy from "@/components/MapViewLazy";
import SearchFilters from "@/components/SearchFilters";
import { api, ApiError, toSearchParams } from "@/lib/api";
import { getDict, getLang } from "@/lib/i18n";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Search bank auctions" };

type Props = { searchParams: Record<string, string | string[] | undefined> };

export default async function SearchPage({ searchParams }: Props) {
  const lang = getLang();
  const t = getDict(lang);
  const params = toSearchParams(searchParams);
  if (!params.get("limit")) params.set("limit", "24");
  const view = searchParams.view === "map" ? "map" : "list";

  let failure = null as unknown; // set inside the catch callback below
  const data = await Promise.all([api.search(params), api.filterMeta()]).catch((err: unknown) => {
    failure = err;
    return null;
  });
  if (!data) {
    const message = failure instanceof ApiError && failure.status === 422 ? failure.message : t.apiDown;
    return <p className="rounded-lg bg-red-50 p-4 text-red-700">{message}</p>;
  }
  const [page, meta] = data;

  const withView = (v: string) => {
    const p = toSearchParams(searchParams);
    p.delete("cursor");
    p.set("view", v);
    return `/search?${p}`;
  };
  const nextHref = page.next_cursor
    ? (() => {
        const p = toSearchParams(searchParams);
        p.set("cursor", page.next_cursor!);
        p.set("view", view);
        return `/search?${p}`;
      })()
    : null;

  const points = page.items
    .filter((i) => i.location.lat != null && i.location.lng != null)
    .map((i) => ({ id: i.id, lat: i.location.lat!, lng: i.location.lng!, title: i.title, price: i.reserve_price.short }));

  return (
    <div className="grid gap-6 lg:grid-cols-[280px_1fr]">
      <aside>
        <SearchFilters meta={meta} t={t} lang={lang} />
      </aside>
      <section className="flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <p className="text-sm text-slate-600">
            <strong className="text-slate-900">{page.total}</strong> {t.results}
          </p>
          <div className="flex overflow-hidden rounded-md border border-slate-300 text-sm">
            <Link href={withView("list")} className={`px-3 py-1 ${view === "list" ? "bg-brand-600 text-white" : "bg-white"}`}>
              {t.list}
            </Link>
            <Link href={withView("map")} className={`px-3 py-1 ${view === "map" ? "bg-brand-600 text-white" : "bg-white"}`}>
              {t.map}
            </Link>
          </div>
        </div>

        {page.items.length === 0 ? (
          <p className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-slate-600">{t.noResults}</p>
        ) : view === "map" ? (
          <MapViewLazy points={points} />
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {page.items.map((item) => (
              <ListingCard key={item.id} item={item} t={t} lang={lang} />
            ))}
          </div>
        )}

        {nextHref && (
          <Link href={nextHref} className="self-center rounded-md border border-slate-300 bg-white px-4 py-2 text-sm hover:border-brand-600">
            {t.loadMore} →
          </Link>
        )}
      </section>
    </div>
  );
}
