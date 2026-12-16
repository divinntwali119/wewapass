const v = (n) => `rgb(var(--${n}) / <alpha-value>)`;
module.exports = {
  content: ['./templates/**/*.html', './static/js/*.js', './interface/**/*.py'],
  darkMode: 'class',
  // Classes composées dans les gabarits (statut-{{ statut }}) : Tailwind ne les voit pas.
  safelist: ['statut', 'verdict', 'point', 'defaut', 'onglet', 'immat'].flatMap((p) => ['vert', 'orange', 'rouge', 'inconnu'].map((s) => `${p}-${s}`)),
  theme: {
    extend: {
      fontFamily: { sans: ['Inter', 'system-ui', 'sans-serif'] },
      colors: {
        page: v('page'), surface: v('surface'), subtle: v('subtle'), fg: v('fg'), muted: v('muted'), line: v('line'),
        vert: { DEFAULT: v('vert'), soft: v('vert-soft') },
        orange: { DEFAULT: v('orange'), soft: v('orange-soft') },
        rouge: { DEFAULT: v('rouge'), soft: v('rouge-soft') },
      },
    },
  },
};
