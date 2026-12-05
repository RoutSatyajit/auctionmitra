"use client";

import { useRouter } from "next/navigation";

export default function LanguageToggle({ lang, label }: { lang: "en" | "hi"; label: string }) {
  const router = useRouter();
  return (
    <button
      type="button"
      className="rounded-md border border-white/40 px-3 py-1 text-sm hover:bg-white/10"
      onClick={() => {
        document.cookie = `lang=${lang === "en" ? "hi" : "en"}; path=/; max-age=31536000; samesite=lax`;
        router.refresh();
      }}
    >
      {label}
    </button>
  );
}
