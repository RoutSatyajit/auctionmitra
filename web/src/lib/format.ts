const IST = "Asia/Kolkata";

export function formatDate(value?: string | null, lang: "en" | "hi" = "en"): string {
  if (!value) return "—";
  return new Date(value).toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: IST,
  });
}

export function formatDateTime(value?: string | null, lang: "en" | "hi" = "en"): string {
  if (!value) return "—";
  return (
    new Date(value).toLocaleString(lang === "hi" ? "hi-IN" : "en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
      timeZone: IST,
    }) + " IST"
  );
}

export function daysUntil(value?: string | null): number | null {
  if (!value) return null;
  return Math.ceil((new Date(value).getTime() - Date.now()) / 86_400_000);
}
