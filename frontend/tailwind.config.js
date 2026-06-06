/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,jsx,ts,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        bank: {
          navy: '#0f2d52',
          blue: '#1e4d91',
          gold: '#c9a227',
        },
      },
    },
  },
  plugins: [],
}
