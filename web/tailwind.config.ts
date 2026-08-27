import type { Config } from "tailwindcss";
import { BRAND_COLOR } from "./lib/theme";

/*
 * Surfaces are SOLID layered greys, not translucent glass over a gradient.
 * A real elevation ramp reads as an application you can trust with your server
 * config; stacked glass reads as a demo. The greys carry a slight blue cast so
 * the orange brand has something to sit against.
 *
 * Every ink value is measured against surface (#0a0a0c):
 *   ink   #f4f4f7  18.1:1
 *   ink-2 #a8a8b4   8.4:1
 *   ink-3 #7e7e94   5.0:1  <- the floor; nothing dimmer is used for text
 */
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "#0a0a0c",
          1: "#111116",
          2: "#17171d",
          3: "#1f1f27",
        },
        line: {
          DEFAULT: "#26262f",
          soft: "#1c1c23",
          strong: "#34343f",
        },
        ink: {
          DEFAULT: "#f4f4f7",
          2: "#a8a8b4",
          3: "#7e7e94",
        },
        brand: {
          DEFAULT: BRAND_COLOR,
          dark: "#c96200",
          light: "#ff9a3d",
          dim: "#3a2408",
        },
        ok: { DEFAULT: "#3ddc97", dim: "#0f2a20" },
        warn: { DEFAULT: "#f5b455", dim: "#2e2109" },
        danger: { DEFAULT: "#f76d6d", dim: "#2e1114" },
      },
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        display: ["var(--font-display)", "var(--font-sans)", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      borderRadius: {
        // Tighter than the stock scale. Large radii on everything is the
        // "soft SaaS template" look; 6-10px reads as tooling.
        DEFAULT: "6px",
        md: "6px",
        lg: "8px",
        xl: "10px",
        "2xl": "14px",
      },
      boxShadow: {
        // The inset top highlight is what makes a dark raised surface look
        // lit rather than merely lighter.
        raise: "inset 0 1px 0 0 rgba(255,255,255,0.04)",
        card: "0 1px 2px rgba(0,0,0,0.4), inset 0 1px 0 0 rgba(255,255,255,0.03)",
        pop: "0 12px 32px -8px rgba(0,0,0,0.7), 0 0 0 1px rgba(255,255,255,0.06)",
        brand: `0 1px 2px rgba(0,0,0,0.4), inset 0 1px 0 0 rgba(255,255,255,0.22)`,
      },
      transitionTimingFunction: {
        out: "cubic-bezier(0.16, 1, 0.3, 1)",
      },
      transitionDuration: {
        fast: "120ms",
        DEFAULT: "180ms",
      },
      keyframes: {
        "fade-up": {
          from: { opacity: "0", transform: "translateY(6px)" },
          to: { opacity: "1", transform: "none" },
        },
        "toast-in": {
          from: { opacity: "0", transform: "translateY(8px) scale(0.98)" },
          to: { opacity: "1", transform: "none" },
        },
        sweep: {
          "100%": { transform: "translateX(100%)" },
        },
        "caret-blink": {
          "0%, 45%": { opacity: "1" },
          "50%, 95%": { opacity: "0" },
        },
      },
      animation: {
        "fade-up": "fade-up 320ms cubic-bezier(0.16, 1, 0.3, 1) both",
        "toast-in": "toast-in 220ms cubic-bezier(0.16, 1, 0.3, 1)",
        sweep: "sweep 1.4s ease-in-out infinite",
        caret: "caret-blink 1.1s steps(1) infinite",
      },
    },
  },
  plugins: [],
};

export default config;
