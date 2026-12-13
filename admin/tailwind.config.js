/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        panel: { 950: "#080b11", 900: "#0c1119", 850: "#101725", 800: "#141c2b", 700: "#1d2739" },
        accent: { 300: "#8ee7ff", 400: "#4fd6f7", 500: "#22c1e0" },
        brand: { 400: "#a78bfa", 500: "#8b5cf6" },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        display: ["Outfit", "system-ui", "sans-serif"],
      },
      boxShadow: { glow: "0 20px 60px -30px rgba(79,214,247,0.45)" },
    },
  },
  plugins: [],
};
