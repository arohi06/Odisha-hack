/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        canvas: '#F7F4EE',
        card: '#FCFAF6',
        sidebar: '#193126',
        forest: {
          DEFAULT: '#287B4B',
          dark: '#193126',
          700: '#1F633C',
        },
        sage: {
          DEFAULT: '#A8BEA3',
          muted: '#E7EEE4',
        },
        ink: {
          DEFAULT: '#19251F',
          muted: '#68736C',
        },
        border: '#E8E5DD',
        warn: '#E78A32',
        danger: '#D94C3D',
        info: '#4D91B5',
        // Keep semantic aliases used across existing components
        navy: '#193126',
        blue: { DEFAULT: '#287B4B', 700: '#1F633C' },
        mist: '#F7F4EE',
      },
      fontFamily: {
        serif: ['"DM Serif Display"', 'Georgia', 'serif'],
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(25, 37, 31, 0.04), 0 4px 12px rgba(25, 37, 31, 0.03)',
      },
    },
  },
  plugins: [],
};
