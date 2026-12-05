import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import ListingCard from "@/components/ListingCard";
import MapViewLazy from "@/components/MapViewLazy";
import { api, ApiError, type ListingDetail } from "@/lib/api";
import { daysUntil, formatDate, formatDateTime } from "@/lib/format";
import { getDict, getLang } from "@/lib/i18n";
import { assetLabel } from "@/lib/labels";

export const dynamic = "force-dynamic";

type Props = { params: { id: string } };

async function load(id: string): Promise<ListingDetail | null> {
  try {
    return await api.listing(id);
  } catch (err) {
    if (err instanceof ApiError && (err.status === 404 || err.status === 422)) return null;
    throw err;
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const item = await load(params.id).catch(() => null);
  if (!item) return { title: "Auction not found" };
  const place = [item.location.city, item.location.state].filter(Boolean).join(", ");
  return {
    title: `${item.title} – ${item.reserve_price.short}`,
    description: `Bank auction in ${place} by ${item.bank.name}. Reserve price ${item.reserve_price.formatted}.`,
  };
}

function Row({ label, value }: { label: string; value?: React.ReactNode }) {
  if (value == null || value === "" || value === "—") return null;
  return (
    <div className="flex justify-between gap-4 py-2 text-sm">
      <dt className="text-slate-500">{label}</dt>
      <dd className="text-right font-medium text-slate-900">{value}</dd>
    </div>
  );
}

const humanise = (key: string) => key.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());

export default async function ListingPage({ params }: Props) {
  const lang = getLang();
  const t = getDict(lang);
  const item = await load(params.id);
  if (!item) notFound();

  const days = daysUntil(item.auction_start);
  const isSample = item.title.startsWith("[Sample]");
  const extra = { ...(item.vehicle ?? {}), ...(item.property ?? {}) };
  const loc = item.location;

  return (
    <article className="flex flex-col gap-6">
      <Link href="/search" className="text-sm text-brand-600 hover:underline">← {t.back}</Link>

      {isSample && <p className="rounded-lg bg-amber-50 px-4 py-2 text-sm text-amber-800">{t.sampleNotice}</p>}

      <header className="flex flex-col gap-2">
        <span className="w-fit rounded-full bg-brand-50 px-2 py-0.5 text-xs font-medium text-brand-700">
          {assetLabel(item.asset_type, lang)}
        </span>
        <h1 className="text-2xl font-semibold">{item.title}</h1>
        <p className="text-slate-600">{[loc.address, loc.district, loc.state, loc.pincode].filter(Boolean).join(", ")}</p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <div className="flex flex-col gap-6">
          <section className="grid gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-3">
            <div>
              <p className="text-xs text-slate-500">{t.reservePrice}</p>
              <p className="text-2xl font-semibold">{item.reserve_price.formatted}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">{t.emd}</p>
              <p className="text-lg font-medium">{item.emd_amount?.formatted ?? "—"}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">{t.auctionStarts}</p>
              <p className="font-medium">{formatDateTime(item.auction_start, lang)}</p>
              {days !== null && days >= 0 && (
                <p className="text-sm font-medium text-amber-700">{days === 0 ? t.today : `${days} ${t.daysLeft}`}</p>
              )}
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="mb-2 font-semibold">{t.details}</h2>
            <dl className="divide-y divide-slate-100">
              <Row label={t.emdLastDate} value={formatDate(item.emd_last_date, lang)} />
              <Row label={t.inspection} value={formatDate(item.inspection_date, lang)} />
              <Row label={t.auctionEnds} value={formatDateTime(item.auction_end, lang)} />
              <Row label={t.bidIncrement} value={item.bid_increment?.formatted} />
              {Object.entries(extra).map(([k, v]) => (
                <Row key={k} label={humanise(k)} value={k === "area_sqft" && v ? `${v} sq ft` : (v as string | number | null) ?? undefined} />
              ))}
            </dl>
            {item.description && <p className="mt-3 text-sm text-slate-600">{item.description}</p>}
          </section>

          {loc.lat != null && loc.lng != null && (
            <MapViewLazy points={[{ id: item.id, lat: loc.lat, lng: loc.lng, title: item.title, price: item.reserve_price.short }]} height={300} />
          )}

          {item.price_history.length > 0 && (
            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="mb-2 font-semibold">{t.priceHistory}</h2>
              <ul className="text-sm">
                {item.price_history.map((p) => (
                  <li key={p.at}>{formatDate(p.at, lang)}: {p.old_value} → {p.new_value}</li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <aside className="flex flex-col gap-4">
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="mb-2 font-semibold">{t.bankAndBranch}</h2>
            <p className="font-medium">{item.bank.name}</p>
            {item.branch && <p className="text-sm text-slate-600">{item.branch.name} · IFSC {item.branch.ifsc}</p>}
          </section>

          {item.contacts.length > 0 && (
            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="mb-2 font-semibold">{t.officialContact}</h2>
              {item.contacts.map((c, i) => (
                <div key={i} className="flex flex-col gap-1 text-sm">
                  <p className="font-medium">{c.officer_name}</p>
                  {c.role && <p className="text-slate-500">{c.role}</p>}
                  {c.phone && (
                    <a href={`tel:${c.phone}`} className="w-fit rounded-md bg-green-600 px-3 py-1.5 font-medium text-white hover:bg-green-700">
                      {t.call} {c.phone}
                    </a>
                  )}
                  {c.email && <a href={`mailto:${c.email}`} className="text-brand-600 hover:underline">{c.email}</a>}
                </div>
              ))}
            </section>
          )}

          <section className="flex flex-col gap-2">
            {item.notice_url && (
              <a href={item.notice_url} target="_blank" rel="noopener noreferrer" className="rounded-md border border-slate-300 bg-white px-4 py-2 text-center text-sm hover:border-brand-600">
                {t.officialNotice} ↗
              </a>
            )}
            {item.platform_url && (
              <a href={item.platform_url} target="_blank" rel="noopener noreferrer" className="rounded-md bg-brand-600 px-4 py-2 text-center text-sm font-medium text-white hover:bg-brand-700">
                {t.bidOnPortal} ↗
              </a>
            )}
            <Link href="/how-to-bid" className="text-center text-sm text-brand-600 hover:underline">{t.howToBid}</Link>
          </section>

          <section className="rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm">
            <h2 className="mb-2 font-semibold text-amber-900">{t.checklist}</h2>
            <ul className="list-disc space-y-1 pl-5 text-amber-900">
              {t.checklistItems.map((c) => <li key={c}>{c}</li>)}
            </ul>
            <p className="mt-3 text-xs text-amber-800">{item.disclaimer}</p>
          </section>
        </aside>
      </div>

      {item.related.length > 0 && (
        <section>
          <h2 className="mb-3 text-lg font-semibold">{t.similar}</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {item.related.map((r) => <ListingCard key={r.id} item={r} t={t} lang={lang} />)}
          </div>
        </section>
      )}
    </article>
  );
}
