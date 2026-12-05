"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export default function NearMeButton({ label, className }: { label: string; className?: string }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  return (
    <button
      type="button"
      className={className}
      disabled={busy}
      onClick={() => {
        if (!navigator.geolocation) return;
        setBusy(true);
        navigator.geolocation.getCurrentPosition(
          (pos) => {
            const params = new URLSearchParams({
              lat: pos.coords.latitude.toFixed(4),
              lng: pos.coords.longitude.toFixed(4),
              radius_km: "50",
              sort: "distance",
            });
            router.push(`/search?${params}`);
          },
          () => setBusy(false),
          { timeout: 10_000 },
        );
      }}
    >
      {busy ? "…" : label}
    </button>
  );
}
