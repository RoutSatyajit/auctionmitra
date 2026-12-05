// Safe to import from client components (no server-only imports).

export type Lang = "en" | "hi";

export const ASSET_LABELS_HI: Record<string, string> = {
  residential: "आवासीय",
  commercial: "व्यावसायिक",
  land: "ज़मीन / प्लॉट",
  industrial: "औद्योगिक",
  car: "कार",
  two_wheeler: "दोपहिया",
  commercial_vehicle: "वाणिज्यिक वाहन",
  machinery: "मशीनरी",
};

export const ASSET_LABELS_EN: Record<string, string> = {
  residential: "Residential",
  commercial: "Commercial",
  land: "Land / plot",
  industrial: "Industrial",
  car: "Car",
  two_wheeler: "Two-wheeler",
  commercial_vehicle: "Commercial vehicle",
  machinery: "Machinery",
};

export function assetLabel(value: string, lang: Lang): string {
  return (lang === "hi" ? ASSET_LABELS_HI : ASSET_LABELS_EN)[value] ?? value;
}
