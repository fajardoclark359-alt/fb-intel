/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx}",
    "./components/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        fb: {
          blue: "#1877F2",
          dark: "#1a1a1b",
          gray: "#f0f2f5",
        },
      },
    },
  },
  plugins: [],
}