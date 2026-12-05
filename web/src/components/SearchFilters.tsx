"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

import type { FilterMeta } from "@/lib/api";
import type { Dict } from "@/lib/i18n";
import { assetLabel, type Lang } from "@/lib/labels";

const field = "w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-sm";

export default function SearchFilters({ meta, t, lang }: { meta: FilterMeta; t: Dict; lang: Lang }) {
  const router = useRouter();
  const current = useSearchParams();
  const [form, setForm] = useState({
    q: current.get("q") ?? "",
    state: current.get("state") ?? "",
    asset_type: current.get("asset_type") ?? "",
    bank: current.get("bank") ?? "",
    min_price: current.get("min_price") ?? "",
    max_price: current.get("max_price") ?? "",
    sort: current.get("sort") ?? "date",
  });
  const hasPoint = Boolean(current.get("lat") && current.get("lng"));
  const set = (key: keyof typeof form) => (e: { target: { value: string } }) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  function apply() {
    const params = new URLSearchParams();
    Object.entries(form).forEach(([k, v]) => v && params.set(k, v));
    if (hasPoint) {
      ["lat", "lng", "radius_km"].forEach((k) => {
        const v = current.get(k);
        if (v) params.set(k, v);
      });
    } else if (params.get("sort") === "distance") {
      params.set("sort", "date");
    }
    if (current.get("view")) params.set("view", current.get("view")!);
    router.push(`/search?${params}`);
  }

  return (
    <form
      className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4"
      onSubmit={(e) => {
        e.preventDefault();
        apply();
      }}
    >
      <h2 className="font-medium">{t.filters}</h2>
      <input className={field} placeholder={t.searchPlaceholder} value={form.q} onChange={set("q")} />
      <select className={field} value={form.state} onChange={set("state")} aria-label={t.allStates}>
        <option value="">{t.allStates}</option>
        {meta.states.map((s) => (
          <option key={s.value} value={s.value}>
            {s.label} ({s.count})
          </option>
        ))}
      </select>
      <select className={field} value={form.asset_type} onChange={set("asset_type")} aria-label={t.allTypes}>
        <option value="">{t.allTypes}</option>
        {meta.asset_types.map((a) => (
          <option key={a.value} value={a.value}>
            {assetLabel(a.value, lang)} ({a.count})
          </option>
        ))}
      </select>
      <select className={field} value={form.bank} onChange={set("bank")} aria-label={t.allBanks}>
        <option value="">{t.allBanks}</option>
        {meta.banks.map((b) => (
          <option key={b.value} value={b.value}>
            {b.label} ({b.count})
          </option>
        ))}
      </select>
      <div className="grid grid-cols-2 gap-2">
        <input className={field} inputMode="numeric" placeholder={t.minPrice} value={form.min_price} onChange={set("min_price")} />
        <input className={field} inputMode="numeric" placeholder={t.maxPrice} value={form.max_price} onChange={set("max_price")} />
      </div>
      <label className="text-sm text-slate-600">
        {t.sortBy}
        <select className={`${field} mt-1`} value={form.sort} onChange={set("sort")}>
          <option value="date">{t.sortDate}</option>
          <option value="price_asc">{t.sortPriceAsc}</option>
          <option value="price_desc">{t.sortPriceDesc}</option>
          {hasPoint && <option value="distance">{t.sortDistance}</option>}
        </select>
      </label>
      <div className="flex gap-2">
        <button type="submit" className="flex-1 rounded-md bg-brand-600 px-3 py-2 text-sm font-medium text-white hover:bg-brand-700">
          {t.apply}
        </button>
        <button
          type="button"
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          onClick={() => router.push("/search")}
        >
          {t.clear}
        </button>
      </div>
    </form>
  );
}
