import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg:         '#09090b',
        surface:    '#0f0f12',
        'surface-2':'#18181c',
        border:     'rgba(255,255,255,0.07)',
        text:       '#e4e4e7',
        muted:      '#71717a',
        accent:     '#f59e0b',
        'accent-2': '#10b981',
        danger:     '#ef4444',
      },
      fontFamily: {
        heading: ['Space Grotesk Variable', 'sans-serif'],
        body:    ['Inter Variable', 'sans-serif'],
        mono:    ['JetBrains Mono Variable', 'monospace'],
      },
      backgroundImage: {
        'amber-glow': 'radial-gradient(ellipse 60% 40% at 50% 0%, rgba(245,158,11,0.12), transparent 70%)',
      },
    },
  },
  plugins: [],
} satisfies Config;
