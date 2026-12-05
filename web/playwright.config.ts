import { defineConfig } from "@playwright/test";

// Needs the backend running with seed data (docker compose up) and `npm run dev`.
export default defineConfig({
  testDir: "./tests",
  use: { baseURL: process.env.WEB_URL ?? "http://localhost:3000" },
});
