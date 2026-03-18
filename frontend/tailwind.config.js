/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // All colors reference CSS variables so dark/light mode works at runtime.
        // The <alpha-value> placeholder lets Tailwind opacity modifiers work (e.g. bg-neon-green/20).
        bg: {
          base:   "rgb(var(--bg-base)   / <alpha-value>)",
          panel:  "rgb(var(--bg-panel)  / <alpha-value>)",
          card:   "rgb(var(--bg-card)   / <alpha-value>)",
          hover:  "rgb(var(--bg-hover)  / <alpha-value>)",
          border: "rgb(var(--bg-border) / <alpha-value>)",
        },
        txt: {
          primary:   "rgb(var(--txt-primary)   / <alpha-value>)",
          secondary: "rgb(var(--txt-secondary) / <alpha-value>)",
          muted:     "rgb(var(--txt-muted)     / <alpha-value>)",
        },
        neon: {
          green:  "rgb(var(--neon-green)  / <alpha-value>)",
          red:    "rgb(var(--neon-red)    / <alpha-value>)",
          yellow: "rgb(var(--neon-yellow) / <alpha-value>)",
          blue:   "rgb(var(--neon-blue)   / <alpha-value>)",
        },
      },
      fontFamily: {
        sans:  ["Inter", "system-ui", "sans-serif"],
        mono:  ["'JetBrains Mono'", "'Roboto Mono'", "Courier New", "monospace"],
      },
    },
  },
  plugins: [],
};
