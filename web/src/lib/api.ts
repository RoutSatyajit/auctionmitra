// Typed client for the AuctionMitra backend API (matches backend/app/schemas/listing.py).

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Money = { amount: number; formatted: string; short: string };
export type Bank = { name: string; short_name: string; type: string; website?: string | null };
export type Location = {
  address?: string | null;
  city?: string | null;
  district?: string | null;
  state?: string | null;
  pincode?: string | null;
  lat?: number | null;
  lng?: number | null;
};

export type ListingSummary = {
  id: string;
  title: string;
  asset_type: string;
  status: string;
  bank: Bank;
  location: Location;
  reserve_price: Money;
  emd_amount?: Money | null;
  auction_start?: string | null;
  emd_last_date?: string | null;
  distance_km?: number | null;
};

export type ListingPage = { items: ListingSummary[]; total: number; next_cursor?: string | null };

export type ListingDetail = ListingSummary & {
  description?: string | null;
  branch?: { name: string; ifsc: string; city?: string | null; state?: string | null } | null;
  bid_increment?: Money | null;
  inspection_date?: string | null;
  auction_end?: string | null;
  notice_url?: string | null;
  platform_url?: string | null;
  contacts: { officer_name?: string | null; phone?: string | null; email?: string | null; role?: string | null }[];
  vehicle?: Record<string, string | number | null> | null;
  property?: Record<string, string | number | null> | null;
  images: string[];
  price_history: { at: string; old_value?: string | null; new_value?: string | null }[];
  related: ListingSummary[];
  disclaimer: string;
};

export type CountItem = { value: string; label: string; count: number };
export type FilterMeta = {
  states: CountItem[];
  districts: CountItem[];
  asset_types: CountItem[];
  banks: CountItem[];
  vehicle_makes: CountItem[];
  price: { min?: number | null; max?: number | null };
};
export type Stats = {
  total_active: number;
  by_state: CountItem[];
  by_asset_type: CountItem[];
  auctions_next_7_days: number;
};

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

async function get<T>(path: string, params?: URLSearchParams): Promise<T> {
  const url = `${API_URL}/api/v1${path}${params && params.toString() ? `?${params}` : ""}`;
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) {
    let code = `http_${res.status}`;
    let message = res.statusText;
    try {
      const body = await res.json();
      code = body?.error?.code ?? code;
      message = body?.error?.message ?? message;
    } catch {
      // response was not JSON
    }
    throw new ApiError(res.status, code, message);
  }
  return (await res.json()) as T;
}

export const SEARCH_KEYS = [
  "q", "state", "district", "city", "pincode", "asset_type", "bank", "make",
  "min_price", "max_price", "auction_from", "auction_to", "lat", "lng", "radius_km", "sort", "cursor",
] as const;

export function toSearchParams(input: Record<string, string | string[] | undefined>): URLSearchParams {
  const params = new URLSearchParams();
  for (const key of SEARCH_KEYS) {
    const value = input[key];
    if (Array.isArray(value)) value.filter(Boolean).forEach((v) => params.append(key, v));
    else if (value) params.set(key, value);
  }
  return params;
}

export const api = {
  search: (params: URLSearchParams) => get<ListingPage>("/listings", params),
  listing: (id: string) => get<ListingDetail>(`/listings/${encodeURIComponent(id)}`),
  filterMeta: (state?: string) =>
    get<FilterMeta>("/filters/meta", state ? new URLSearchParams({ state }) : undefined),
  stats: () => get<Stats>("/stats"),
};
