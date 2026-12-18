import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        forest: {
          950: "#0A1F14",
          900: "#0F2D1E",
          800: "#163D29",
          700: "#1E5238",
          600: "#286B49",
          100: "#E8F0EB",
          50: "#F3F7F4",
        },
        lime: {
          500: "#65A30D",
          400: "#84CC16",
          300: "#A3E635",
          100: "#ECFCCB",
          50: "#F7FEE7",
        },
        surface: {
          base: "var(--surface-base)",
          card: "var(--surface-card)",
          subtle: "var(--surface-subtle)",
          border: "var(--surface-border)",
        },
      },
      fontFamily: {
        sans: ["var(--font-jakarta)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      boxShadow: {
        subtle: "0 1px 2px 0 rgba(15, 45, 30, 0.04)",
        card: "0 1px 3px 0 rgba(15, 45, 30, 0.05), 0 1px 2px -1px rgba(15, 45, 30, 0.03)",
        elevated: "0 10px 30px -10px rgba(15, 45, 30, 0.12)",
      },
    },
  },
  plugins: [],
};

export default config;
