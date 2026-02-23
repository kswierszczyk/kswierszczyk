module.exports = {
  darkMode: "class",
  content: [
    "./js/**/*.js",
    "../lib/kar_terminal_web.ex",
    "../lib/kar_terminal_web/**/*.*ex",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "Inter",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      colors: {
        brand: "#10b981",
      },
    },
  },
  plugins: [require("@tailwindcss/forms")],
};
