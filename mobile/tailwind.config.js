/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter"', '"Noto Sans Telugu"', "system-ui", "-apple-system", "sans-serif"],
        serif: ['"Source Serif 4"', '"Noto Sans Telugu"', "Georgia", "serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      colors: {
        // Civic Clarity design system tokens backed by CSS custom properties (light + dark theme)
        page: "rgb(var(--color-page) / <alpha-value>)",
        paper: "rgb(var(--color-page) / <alpha-value>)", // legacy alias
        surface: {
          DEFAULT: "rgb(var(--color-surface) / <alpha-value>)",
          raised: "rgb(var(--color-sunken) / <alpha-value>)",
          sunken: "rgb(var(--color-sunken) / <alpha-value>)",
        },
        sunken: "rgb(var(--color-sunken) / <alpha-value>)",
        line: {
          DEFAULT: "rgb(var(--color-line) / <alpha-value>)",
          strong: "rgb(var(--color-line-strong) / <alpha-value>)",
        },
        ink: {
          DEFAULT: "rgb(var(--color-ink) / <alpha-value>)",
          2: "rgb(var(--color-ink-2) / <alpha-value>)",
          3: "rgb(var(--color-ink-3) / <alpha-value>)",
          primary: "rgb(var(--color-ink) / <alpha-value>)",
          secondary: "rgb(var(--color-ink-2) / <alpha-value>)",
          muted: "rgb(var(--color-ink-3) / <alpha-value>)",
        },
        citizen: {
          50: "rgb(var(--color-citizen-50) / <alpha-value>)",
          600: "rgb(var(--color-citizen-600) / <alpha-value>)",
          700: "rgb(var(--color-citizen-700) / <alpha-value>)",
          800: "rgb(var(--color-citizen-800) / <alpha-value>)",
        },
        lawyer: {
          50: "rgb(var(--color-lawyer-50) / <alpha-value>)",
          100: "rgb(var(--color-lawyer-100) / <alpha-value>)",
          700: "rgb(var(--color-lawyer-700) / <alpha-value>)",
          800: "rgb(var(--color-lawyer-800) / <alpha-value>)",
          900: "rgb(var(--color-lawyer-900) / <alpha-value>)",
        },
        admin: {
          50: "rgb(var(--color-admin-50) / <alpha-value>)",
          700: "rgb(var(--color-admin-700) / <alpha-value>)",
          800: "rgb(var(--color-admin-800) / <alpha-value>)",
          900: "rgb(var(--color-admin-900) / <alpha-value>)",
          warn: "rgb(var(--color-admin-warn) / <alpha-value>)",
          warnBg: "rgb(var(--color-admin-warn-bg) / <alpha-value>)",
        },
        highlight: "rgb(var(--color-highlight) / <alpha-value>)",
        brand: {
          50: "rgb(var(--color-citizen-50) / <alpha-value>)",
          100: "#CCE9E3",
          200: "#99D3C7",
          500: "#148980",
          600: "rgb(var(--color-citizen-600) / <alpha-value>)",
          700: "rgb(var(--color-citizen-600) / <alpha-value>)",
          800: "rgb(var(--color-citizen-700) / <alpha-value>)",
          900: "rgb(var(--color-citizen-800) / <alpha-value>)",
        },
        // Semantic risk colors — always paired with icon and word
        risk: {
          green: "rgb(var(--color-risk-green) / <alpha-value>)",
          greenBg: "rgb(var(--color-risk-green-bg) / <alpha-value>)",
          greenBorder: "rgb(var(--color-risk-green-border) / <alpha-value>)",
          greenText: "rgb(var(--color-risk-green) / <alpha-value>)",
          amber: "rgb(var(--color-risk-amber) / <alpha-value>)",
          amberBg: "rgb(var(--color-risk-amber-bg) / <alpha-value>)",
          amberBorder: "rgb(var(--color-risk-amber-border) / <alpha-value>)",
          amberText: "rgb(var(--color-risk-amber) / <alpha-value>)",
          red: "rgb(var(--color-risk-red) / <alpha-value>)",
          redBg: "rgb(var(--color-risk-red-bg) / <alpha-value>)",
          redBorder: "rgb(var(--color-risk-red-border) / <alpha-value>)",
          redText: "rgb(var(--color-risk-red) / <alpha-value>)",
        },
      },
      fontSize: {
        base: ["1rem", { lineHeight: "1.6" }],
        reading: ["1.125rem", { lineHeight: "1.6" }],
      },
      boxShadow: {
        soft: "var(--shadow-soft)",
        float: "var(--shadow-float)",
      },
      borderRadius: {
        control: "12px",
        card: "12px",
        panel: "12px",
        pill: "999px",
      },
      minHeight: {
        touch: "48px",
      },
      minWidth: {
        touch: "48px",
      },
      maxWidth: {
        public: "1120px",
        reading: "720px",
      },
    },
  },
  plugins: [],
};
