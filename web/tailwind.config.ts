import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef6ff",
          100: "#d9eaff",
          600: "#1d5fd6",
          700: "#1749a8",
          900: "#0f2d66",
        },
      },
    },
  },
  plugins: [],
};

export default config;
