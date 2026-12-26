/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "system-ui", "-apple-system", "sans-serif"],
        mono: ['"IBM Plex Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        canvas: "#F6F6F3",
        surface: "#FFFFFF",
        subtle: "#FAFAF8",
        line: "#E4E4DE",
        "line-strong": "#D0D0C8",
        ink: "#121417",
        "ink-secondary": "#5A5E66",
        "ink-muted": "#8A8F99",
        crimson: {
          DEFAULT: "#C8102E",
          dark: "#A00C24",
          soft: "#FDF2F4",
        },
        emerald: {
          DEFAULT: "#0F7A4D",
          soft: "#EEF8F3",
        },
        amber: {
          DEFAULT: "#B45309",
          soft: "#FEF6EC",
        },
      },
    },
  },
  plugins: [],
};
