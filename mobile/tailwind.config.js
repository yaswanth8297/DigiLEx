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
        // Civic Clarity design system tokens (docs/DESIGN_SYSTEM.md)
        page: "#FBFAF7",
        paper: "#FBFAF7", // legacy alias kept for existing citizen pages until R8
        surface: {
          DEFAULT: "#FFFFFF",
          raised: "#F3F1EB",
          sunken: "#F3F1EB",
        },
        sunken: "#F3F1EB",
        line: {
          DEFAULT: "#E4E0D6",
          strong: "#CFC9BC",
        },
        ink: {
          DEFAULT: "#14202B",
          2: "#475467",
          3: "#667085",
          // Legacy aliases kept for existing citizen pages until R8
          primary: "#14202B",
          secondary: "#475467",
          muted: "#667085",
        },
        citizen: {
          50: "#E6F4F1",
          600: "#0F766E",
          700: "#115E59",
          800: "#0D4D49",
        },
        lawyer: {
          50: "#EFF6FF",
          100: "#DBEAFE",
          700: "#1E40AF",
          800: "#1D3B9E",
          900: "#1E3A8A",
        },
        admin: {
          50: "#F3F4F6",
          700: "#374151",
          800: "#1F2937",
          900: "#111827",
          warn: "#B45309",
          warnBg: "#FEF3C7",
        },
        highlight: "#F59E0B",
        // Legacy brand alias mapped to citizen teal until R8 replaces citizen classes
        brand: {
          50: "#E6F4F1",
          100: "#CCE9E3",
          200: "#99D3C7",
          500: "#148980",
          600: "#0F766E",
          700: "#0F766E",
          800: "#115E59",
          900: "#0D4D49",
        },
        // Semantic risk colors — always paired with icon and word
        risk: {
          green: "#166534",
          greenBg: "#DCFCE7",
          greenBorder: "#86EFAC",
          greenText: "#166534",
          amber: "#92400E",
          amberBg: "#FEF3C7",
          amberBorder: "#FCD34D",
          amberText: "#92400E",
          red: "#991B1B",
          redBg: "#FEE2E2",
          redBorder: "#FCA5A5",
          redText: "#991B1B",
        },
      },
      fontSize: {
        base: ["1rem", { lineHeight: "1.6" }],
        reading: ["1.125rem", { lineHeight: "1.6" }],
      },
      boxShadow: {
        soft: "0 1px 3px rgba(20, 32, 43, 0.06), 0 1px 2px rgba(20, 32, 43, 0.04)",
        float: "0 8px 24px rgba(20, 32, 43, 0.08)",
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
