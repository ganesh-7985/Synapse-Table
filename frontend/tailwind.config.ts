import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Clinical-Futurism palette
        slate: {
          950: "#050814",
          925: "#080d1f",
          900: "#0b1225",
        },
        cyan: {
          400: "#22d3ee",
          300: "#67e8f9",
        },
        role: {
          pathologist: "#60a5fa", // clinical blue
          chef: "#f97316",        // warm orange
          anchor: "#a78bfa",      // calming violet
          lead: "#22d3ee",        // accent cyan
        },
      },
      fontFamily: {
        display: ['"Inter Tight"', "system-ui", "sans-serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      backdropBlur: {
        xs: "2px",
      },
      boxShadow: {
        glass: "0 1px 0 0 rgba(255,255,255,0.04) inset, 0 24px 60px -30px rgba(34,211,238,0.25)",
      },
    },
  },
  plugins: [],
} satisfies Config;
