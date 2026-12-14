import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        burgundy: {
          50: '#fff5f6',
          100: '#ffe4e8',
          200: '#f9c8d0',
          300: '#efa0ad',
          500: '#8f2438',
          600: '#7c1d31',
          700: '#65182a',
          800: '#4f1020',
          900: '#3b0b17',
        },
      },
      boxShadow: {
        soft: '0 24px 70px rgba(59, 11, 23, 0.12)',
      },
    },
  },
  plugins: [],
} satisfies Config
