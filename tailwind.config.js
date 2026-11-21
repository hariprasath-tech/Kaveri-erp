/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './templates/**/*.html',
    './static/js/**/*.js',
    './apps/**/templates/**/*.html',
    './apps/**/forms.py',
    './apps/**/views.py',
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        bg: 'rgb(var(--color-bg) / <alpha-value>)',
        surface: 'rgb(var(--color-surface) / <alpha-value>)',
        'surface-2': 'rgb(var(--color-surface-2) / <alpha-value>)',
        ink: 'rgb(var(--color-ink) / <alpha-value>)',
        'ink-muted': 'rgb(var(--color-ink-muted) / <alpha-value>)',
        brand: {
          DEFAULT: 'rgb(var(--color-brand) / <alpha-value>)',
          2: 'rgb(var(--color-brand-2) / <alpha-value>)',
        },
        leaf: 'rgb(var(--color-leaf) / <alpha-value>)',
        warn: 'rgb(var(--color-warn) / <alpha-value>)',
        danger: 'rgb(var(--color-danger) / <alpha-value>)',
        line: 'rgb(var(--color-line) / <alpha-value>)',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        display: ['Fraunces', 'Georgia', 'serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      borderRadius: {
        sm: '8px',
        DEFAULT: '12px',
        md: '12px',
        lg: '20px',
        xl: '24px',
      },
      boxShadow: {
        warm: '0 4px 20px -2px rgba(31, 26, 20, 0.08), 0 2px 6px -1px rgba(31, 26, 20, 0.04)',
        'warm-lg': '0 12px 32px -4px rgba(31, 26, 20, 0.12), 0 4px 12px -2px rgba(31, 26, 20, 0.06)',
        'warm-sm': '0 2px 8px -1px rgba(31, 26, 20, 0.06), 0 1px 3px 0 rgba(31, 26, 20, 0.04)',
      },
      screens: {
        xs: '360px',
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms')({
      strategy: 'class',
    }),
    require('@tailwindcss/typography'),
  ],
};
