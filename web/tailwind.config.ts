import type { Config } from "tailwindcss";
import { BRAND_COLOR } from "./lib/theme";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: BRAND_COLOR,
          dark: "#d96800",
          light: "#ff9933",
        },
        accent: {
          DEFAULT: "#8b7bf6",
          light: "#a99bff",
        },
      },
      fontFamily: {
        sans: ["var(--font-sans)"],
        display: ["var(--font-display)"],
      },
      boxShadow: {
        glow: `0 0 28px -6px ${BRAND_COLOR}80`,
        "glow-lg": `0 0 56px -12px ${BRAND_COLOR}99`,
        "glow-accent": "0 0 28px -6px #8b7bf680",
      },
      keyframes: {
        aurora: {
          "0%, 100%": { transform: "translate(0, 0) scale(1)" },
          "50%": { transform: "translate(4%, -3%) scale(1.08)" },
        },
        "gradient-pan": {
          "0%": { backgroundPosition: "0% 50%" },
          "100%": { backgroundPosition: "200% 50%" },
        },
        "glow-pulse": {
          "0%, 100%": { opacity: "0.6" },
          "50%": { opacity: "1" },
        },
      },
      animation: {
        aurora: "aurora 18s ease-in-out infinite",
        "gradient-pan": "gradient-pan 6s linear infinite",
        "glow-pulse": "glow-pulse 3s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};

export default config;
