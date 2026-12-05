import Link from "next/link";

import type { ListingSummary } from "@/lib/api";
import { daysUntil, formatDate } from "@/lib/format";
import type { Dict } from "@/lib/i18n";
import { assetLabel, type Lang } from "@/lib/labels";

export default function ListingCard({ item, t, lang }: { item: ListingSummary; t: Dict; lang: Lang }) {
  const days = daysUntil(item.auction_start);
  const place = [item.location.city, item.location.state].filter(Boolean).join(", ");
  return (
    <Link
      href={`/listings/${item.id}`}
      className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-brand-600 hover:shadow"
    >
      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="rounded-full bg-brand-50 px-2 py-0.5 font-medium text-brand-700">
          {assetLabel(item.asset_type, lang)}
        </span>
        <span className="text-slate-500">{item.bank.short_name}</span>
      </div>
      <h3 className="line-clamp-2 font-medium text-slate-900">{item.title}</h3>
      <p className="text-sm text-slate-600">{place}</p>
      <div className="mt-auto flex items-end justify-between gap-2">
        <div>
          <p className="text-xs text-slate-500">{t.reservePrice}</p>
          <p className="text-lg font-semibold text-slate-900">{item.reserve_price.short}</p>
        </div>
        <div className="text-right text-xs text-slate-600">
          <p>{formatDate(item.auction_start, lang)}</p>
          {days !== null && days >= 0 && (
            <p className="font-medium text-amber-700">{days === 0 ? t.today : `${days} ${t.daysLeft}`}</p>
          )}
          {item.distance_km != null && (
            <p>
              {item.distance_km} {t.kmAway}
            </p>
          )}
        </div>
      </div>
    </Link>
  );
}
