"use client";

import "leaflet/dist/leaflet.css";

import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";

export type MapPoint = { id: string; lat: number; lng: number; title: string; price: string };

const INDIA_CENTRE: [number, number] = [22.5, 79];

export default function MapView({ points, height = 480 }: { points: MapPoint[]; height?: number }) {
  const centre: [number, number] = points.length === 1 ? [points[0].lat, points[0].lng] : INDIA_CENTRE;
  const bounds = points.length > 1 ? (points.map((p) => [p.lat, p.lng]) as [number, number][]) : undefined;
  return (
    <MapContainer
      center={centre}
      zoom={points.length === 1 ? 14 : 5}
      bounds={bounds}
      boundsOptions={{ padding: [40, 40] }}
      scrollWheelZoom={false}
      style={{ height, width: "100%", borderRadius: 12 }}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {points.map((p) => (
        <CircleMarker
          key={p.id}
          center={[p.lat, p.lng]}
          radius={9}
          pathOptions={{ color: "#1749a8", fillColor: "#1d5fd6", fillOpacity: 0.8 }}
        >
          <Popup>
            <a href={`/listings/${p.id}`} className="font-medium">
              {p.title}
            </a>
            <br />
            {p.price}
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}
