/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#07111f',
        panel: '#0d1a2a',
        panel2: '#101f31',
        line: '#22344c',
        amber: '#f4b740',
        amber2: '#ffd36a',
        redline: '#f05252',
        surplus: '#55a7ff'
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        mono: ['IBM Plex Mono', 'ui-monospace', 'SFMono-Regular', 'monospace']
      },
      boxShadow: {
        terminal: '0 22px 80px rgba(0, 0, 0, 0.35)'
      }
    }
  },
  plugins: []
};
