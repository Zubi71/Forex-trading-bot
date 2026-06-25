/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: '#0B0E14',
        surface: '#151924',
        primary: '#FFD700', // Gold color for XAUUSD Bot
        success: '#00C853',
        danger: '#D50000',
        textMain: '#E0E0E0',
        textMuted: '#9E9E9E',
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'monospace'],
        sans: ['Inter', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
