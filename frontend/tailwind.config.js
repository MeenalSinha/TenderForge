/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'Menlo', 'Monaco', 'Courier New', 'monospace'],
      },
      colors: {
        canvas: {
          DEFAULT: '#FAF9F6',
          sidebar: '#F2F0EB',
          muted: '#F5F3EE',
          subtle: '#EFECE6',
        },
        surface: {
          DEFAULT: '#FFFFFF',
          raised: '#FFFFFF',
          hover: '#F7F5F0',
        },
        ink: {
          900: '#1C1917',
          800: '#292524',
          700: '#44403C',
          600: '#57534E',
          500: '#78716C',
          400: '#A8A29E',
        },
        burgundy: {
          50: '#FBF4F5',
          100: '#F5E4E7',
          200: '#E8CDD2',
          500: '#8C2D3C',
          600: '#7B2331',
          700: '#6E1E2B',
          800: '#5A1722',
          900: '#451019',
        },
        warm: {
          100: '#F5F3EE',
          200: '#E5E1D8',
          300: '#D6D1C6',
          400: '#BFB9AC',
        },
        semantic: {
          success: '#2E6F4E',
          'success-bg': '#EFF6F2',
          'success-border': '#C8E0D3',
          warning: '#A16207',
          'warning-bg': '#FEF9EC',
          'warning-border': '#F2DFB0',
          error: '#991B1B',
          'error-bg': '#FEF2F2',
          'error-border': '#F1C7C7',
          info: '#2B5B84',
          'info-bg': '#EFF5FA',
          'info-border': '#C8DCEF',
        },
        // Remap legacy navy tokens to warm light-theme equivalents for seamless view migration
        navy: {
          975: '#F2F0EB',
          950: '#FAF9F6',
          900: '#F5F3EE',
          850: '#FFFFFF',
          800: '#F7F5F0',
          750: '#EFECE6',
          700: '#E5E1D8',
          650: '#D6D1C6',
        },
        border: {
          subtle: '#E5E1D8',
          muted: '#EFECE6',
          accent: '#D6D1C6',
        },
        brand: {
          50: '#FBF4F5',
          100: '#F5E4E7',
          500: '#6E1E2B',
          600: '#6E1E2B',
          700: '#5A1722',
          blue: '#2B5B84',
          emerald: '#2E6F4E',
          purple: '#6E1E2B',
          amber: '#A16207',
        },
      },
      boxShadow: {
        'card-subtle': '0 1px 2px 0 rgba(28, 25, 23, 0.04)',
        'card-hover': '0 4px 12px -2px rgba(28, 25, 23, 0.07), 0 0 0 1px #D6D1C6',
        'dropdown': '0 10px 24px -4px rgba(28, 25, 23, 0.12), 0 0 0 1px #E5E1D8',
      },
    },
  },
  plugins: [],
}
