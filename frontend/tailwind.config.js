/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        term: {
          bg: "#0a0e14",
          panel: "#11161f",
          border: "#1e2735",
          green: "#26a69a",
          red: "#ef5350",
          amber: "#ffb300",
          cyan: "#29b6f6",
          muted: "#6b7a90",
        },
      },
      fontFamily: {
        mono: ["JetBrains Mono", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};
