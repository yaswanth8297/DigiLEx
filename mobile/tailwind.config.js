/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Instrument Sans"', '"Noto Sans Telugu"', "system-ui", "-apple-system", "sans-serif"],
        serif: ['"Newsreader"', '"Noto Sans Telugu"', "Georgia", "serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        // Warm paper + legal ink neutral ramp (unslop direction: paper, ink, statute books)
        paper: "#f7f6f2",
        surface: {
          DEFAULT: "#ffffff",
          raised: "#f0eee9",
          sunken: "#eae7e0",
        },
        line: {
          DEFAULT: "rgba(20, 25, 35, 0.09)",
          strong: "rgba(20, 25, 35, 0.16)",
        },
        ink: {
          primary: "#141923",
          secondary: "#475060",
          muted: "#5f6773",
        },
        // Single restrained accent: fountain-pen legal ink (WCAG >= 8.5:1 with white)
        brand: {
          50: "#eff3f9",
          100: "#dfe7f3",
          200: "#c0cfe6",
          500: "#2e5490",
          600: "#23467d",
          700: "#1b3b6f",
          800: "#132a50",
          900: "#0d1d38",
        },
        // Toned semantic risk colors — always paired with icon and word
        risk: {
          greenBg: "#eef6f1",
          greenBorder: "#b7dbc5",
          greenText: "#165236",
          amberBg: "#faf4e6",
          amberBorder: "#e4cfa0",
          amberText: "#734608",
          redBg: "#fbf0ef",
          redBorder: "#e5bab6",
          redText: "#8a1c1c",
        },
      },
      fontSize: {
        base: ["1rem", { lineHeight: "1.55" }],
      },
      boxShadow: {
        soft: "0 1px 2px rgba(20, 25, 35, 0.04)",
        float: "0 8px 24px rgba(20, 25, 35, 0.07)",
      },
      borderRadius: {
        control: "10px",
        card: "14px",
        panel: "18px",
      },
      minHeight: {
        touch: "48px",
      },
      minWidth: {
        touch: "48px",
      },
    },
  },
  plugins: [],
};
