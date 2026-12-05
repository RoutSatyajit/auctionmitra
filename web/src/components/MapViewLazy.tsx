"use client";

import dynamic from "next/dynamic";

// Leaflet needs the browser window, so the map renders on the client only.
const MapViewLazy = dynamic(() => import("./MapView"), {
  ssr: false,
  loading: () => <div className="h-[480px] w-full animate-pulse rounded-xl bg-slate-100" />,
});

export default MapViewLazy;
