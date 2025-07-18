/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        iris: {
          60: '#A5A6F6',
          100: '#5D5FEF',
        },
        pink: {
          light: 'rgba(255, 206, 207, 0.3)',
        },
        purple: {
          light: 'rgba(93, 95, 239, 0.3)',
        }
      },
      fontFamily: {
        'public-sans': ['Public Sans', 'sans-serif'],
      },
      backgroundImage: {
        'gradient-text': 'linear-gradient(90deg, #4A83F7 0%, #DA79A6 100%)',
        'gradient-bg': 'linear-gradient(180deg, #FFFFFF 47.6%, rgba(255, 206, 207, 0.3) 70.67%, rgba(93, 95, 239, 0.3) 100%)',
      },
      boxShadow: {
        'header': '0px 4px 4px rgba(241, 120, 182, 0.25)',
      }
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
  ],
}