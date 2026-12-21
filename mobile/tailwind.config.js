/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eff6ff",
          100: "#dbeafe",
          200: "#bfdbfe",
          500: "#2563eb",
          600: "#1d4ed8",
          700: "#1e40af",
          800: "#1e3a8a",
          900: "#172554",
        },
        risk: {
          greenBg: "#ecfdf5",
          greenBorder: "#059669",
          greenText: "#065f46",
          amberBg: "#fffbeb",
          amberBorder: "#d97706",
          amberText: "#92400e",
          redBg: "#fef2f2",
          redBorder: "#dc2626",
          redText: "#991b1b",
        },
      },
      fontSize: {
        base: ["1rem", { lineHeight: "1.5" }],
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
