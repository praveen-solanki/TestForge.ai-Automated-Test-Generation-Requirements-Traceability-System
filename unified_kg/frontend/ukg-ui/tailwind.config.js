/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: '#0f1117',
        card: '#1a1d2e',
        border: '#2a2d3e',
        primary: '#6366f1',
        green: '#22c55e',
        red: '#ef4444',
        yellow: '#f59e0b',
        blue: '#3b82f6',
        purple: '#a855f7',
        orange: '#f97316',
        gray: '#6b7280'
      }
    },
  },
  plugins: [],
}
