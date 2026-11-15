/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './templates/**/*.html',
    './apps/**/templates/**/*.html',
    './apps/**/*.html',
    './apps/**/*.py',
    './static/**/*.js',
    './apps/**/static/**/*.js',
  ],
  theme: {
    extend: {
      colors: {
        onyx: '#0B0F19',
        amber: {
          50: '#FFFBEB',
          100: '#FEF3C7',
          200: '#FDE68A',
          300: '#FCD34D',
          400: '#FBBF24',
          500: '#F59E0B',
          600: '#D97706',
          700: '#B45309',
          800: '#92400E',
          900: '#78350F',
          950: '#451A03',
        },
      },
    },
  },
  plugins: [],
}
