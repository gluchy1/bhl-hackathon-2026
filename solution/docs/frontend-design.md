# Wytyczne frontend: styl inspirowany Diia

Źródło: opracowanie dostarczone przez zespół 2026-12-05. Wartości CSS, gradienty, odstępy, promienie i animacje to autorska rekonstrukcja, a nie eksport z Figmy ani audyt kodu Diia. Linków zewnętrznych nie weryfikowaliśmy. Gdy powstanie kod frontendu, tokeny w kodzie stają się źródłem prawdy i bloki CSS stąd należy usunąć.

## Otwarta rozbieżność z propozycją rozwiązania

[Propozycja powodziowa, sekcja 4](../../prep/flood-prediction-proposal.md#4-wymagania-mapy-offline-i-ux-20-oceny) wymaga układu pod stres: **OLED dark mode i kontrast AAA**. Ten styl to jasne pastele i półprzezroczyste karty. Zespół musi zdecydować przed budową UI. Do tego czasu: układ, mapa i limit tapnięć z propozycji; komponenty, geometria i typografia stąd. Kolory mapy (`P10/P50/P90`, status obiektów) zawsze z propozycji i nigdy jako jedyny nośnik informacji.

## Kierunek

Aplikacja mobile-first, spokojna, lekka, nowoczesna i funkcjonalna. Odwrócony schemat: kolorowe tło, czarno-białe komponenty.

| Cecha | Wytyczna |
|---|---|
| Tło | Miękki gradient na całym ekranie (app shell), nigdy osobno na komponentach |
| Karty | Białe lub mleczne, półprzezroczyste (54–72%), przepuszczają kolor tła |
| Przyciski | Czysta czerń, pigułka, 56px |
| Typografia | Duża, geometryczna, regular; hierarchia rozmiarem, nie pogrubieniem |
| Ikony | Białe, konturowe, w czarnych okręgach 40px |
| Obramowania i cienie | Minimalne lub brak |
| Nawigacja | Czarny bottom bar, 64px + safe area |

**Unikać:** niebieskich przycisków primary, generycznego Material Design, nadmiaru glassmorphismu, ciężkich cieni, neonów, wielu konkurujących akcentów, gradientowych przycisków, ramek wokół wszystkiego, nadmiaru badge'y, drobnego tekstu, przeładowanych dashboardów, zbędnych ozdobników.

**Branding:** własna nazwa i treść; bez oficjalnych godeł, logo i reprodukcji dokumentów.

## Zasady implementacji

- Tylko tokeny semantyczne, bez wartości na sztywno. Komponenty wielokrotnego użytku.
- WCAG AA minimum, semantyczny HTML, obsługa klawiatury, widoczny focus, dynamiczny rozmiar tekstu i reflow, safe areas, `prefers-reduced-motion`.
- **Offline:** fonty, ikony i style tylko z bundla, bez CDN i Google Fonts.
- **Energia:** `backdrop-filter` używać oszczędnie, nie nad mapą ani canvasem.

## Typografia

Domyślnie **Manrope**, self-hosted. Oryginalny krój Diia to `e-Ukraine` ([materiały](https://thedigital.gov.ua/fonts)): użyć dopiero po sprawdzeniu licencji. Alternatywy: Inter, Onest, Golos Text. Sprawdzić polskie znaki.

| Token | Rozmiar / interlinia | Waga |
|---|---|---|
| display | 40 / 44px | 400 |
| h1 | 32 / 38px | 400 |
| h2 | 24 / 30px | 400 |
| h3 | 20 / 26px | 400 |
| body-lg | 16 / 24px | 400 |
| body | 14 / 20px | 400 |
| caption | 12 / 16px | 400 |
| micro | 11 / 14px | 400 |
| button | 16 / 20px | 500 |

## Layout i geometria

Grid 4px. Siatka kafelków usług: dwie kolumny (ikona w lewym górnym rogu, nazwa na dole).

| Element | Wartość |
|---|---|
| Margines ekranu | 24px |
| Odstęp sekcji | 32px |
| Odstęp między kartami | 8–12px |
| Padding karty | 16–20px |
| Radius małej / dużej karty | 16 / 24px |
| Radius bottom sheet | 28px |
| Wysokość przycisku i inputa | 56px |
| Obszar dotykowy | min. 48px |

## Animacje

Płynne i przewidywalne, bez agresywnych sprężyn.

| Interakcja | Czas | Efekt |
|---|---|---|
| Kliknięcie kafelka lub przycisku | 120ms | scale 0.98 |
| Zmiana koloru przycisku | 220ms | ease |
| Przejście ekranu | 280ms | slide + fade |
| Bottom sheet | 350ms | slide up |
| Zmiana dokumentu w karuzeli | 280ms | horizontal snap |
| Powiadomienie | 220ms | slide + fade |
| Zmiana gradientu | 800ms | crossfade |

## `tokens.css`

Względem opracowania: przyciemnione `--text-muted`, `--success`, `--error` (oryginały nie dawały kontrastu 4.5:1 na części teł) oraz `--text-secondary` (żeby pozostał ciemniejszy od muted) i dodane gradienty `ocean`, `neutral`.

```css
:root {
  --font-family: "Manrope", system-ui, sans-serif;
  --font-display: 40px;
  --font-h1: 32px;
  --font-h2: 24px;
  --font-h3: 20px;
  --font-body-lg: 16px;
  --font-body: 14px;
  --font-caption: 12px;
  --font-micro: 11px;
  --weight-regular: 400;
  --weight-medium: 500;
  --weight-semibold: 600;
  --leading-display: 1.1;
  --leading-heading: 1.2;
  --leading-body: 1.5;
  --tracking-heading: -0.035em;
  --tracking-body: -0.01em;

  --black: #000000;
  --white: #ffffff;
  --gray-100: #f5f5f5;
  --gray-200: #e5e5e5;
  --gray-400: #a3a3a3;
  --gray-600: #666666;
  --gray-800: #262626;
  --sky: #a6d0e8;
  --aqua: #c5e4e4;
  --mint: #bde7d3;
  --lime: #e4eccb;
  --lilac: #dcd6ed;
  --rose: #ecd6db;

  --text-primary: var(--black);
  --text-secondary: #333333;
  --text-muted: #444444;
  --text-inverse: var(--white);
  --surface-solid: var(--white);
  --surface-soft: rgb(255 255 255 / 54%);
  --surface-medium: rgb(255 255 255 / 72%);
  --surface-strong: rgb(255 255 255 / 92%);
  --border-subtle: rgb(0 0 0 / 8%);
  --border-default: rgb(0 0 0 / 16%);
  --action-primary: var(--black);
  --action-hover: #222222;
  --action-active: #333333;
  --action-disabled: #bfc9c9;
  --success: #0f5c34;
  --success-bg: #d3e7c5;
  --warning: #8a5700;
  --warning-bg: #f6e8bc;
  --error: #a31b1b;
  --error-bg: #f5d6d6;

  --gradient-default: linear-gradient(145deg, #a6d0e8 0%, #c5e4e4 55%, #e4eccb 100%);
  --gradient-mint: linear-gradient(145deg, #7ccbcb, #bde7d3, #e9eec4);
  --gradient-lavender: linear-gradient(145deg, #b6c7e8, #dcd6ed, #ecd6db);
  --gradient-warm: linear-gradient(145deg, #e7c9b0, #f1e8cc, #d4e5ce);
  --gradient-ocean: linear-gradient(145deg, #75c8df, #b7e2df, #dcece9);
  --gradient-neutral: linear-gradient(145deg, #dfe4e8, #eef0eb, #f5f5ef);

  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;
  --space-12: 48px;
  --space-16: 64px;
  --radius-xs: 8px;
  --radius-sm: 12px;
  --radius-md: 16px;
  --radius-lg: 20px;
  --radius-xl: 24px;
  --radius-sheet: 28px;
  --radius-pill: 9999px;

  --page-padding: 24px;
  --section-gap: 32px;
  --card-padding: 16px;
  --card-gap: 8px;
  --control-height: 56px;
  --touch-target: 48px;
  --icon-size: 24px;
  --icon-container: 40px;
  --navigation-height: 64px;
  --content-max-width: 640px;

  --shadow-card: none;
  --shadow-sheet: 0 -8px 32px rgb(0 0 0 / 8%);
  --glass-blur: 16px;
  --duration-fast: 120ms;
  --duration-normal: 220ms;
  --duration-slow: 350ms;
  --ease-standard: cubic-bezier(.2, 0, 0, 1);
  --ease-enter: cubic-bezier(.16, 1, .3, 1);
  --z-navigation: 10;
  --z-overlay: 20;
  --z-sheet: 30;
  --z-toast: 40;
}
```

## `components.css`

Względem opracowania: czarny focus (biały na przyciskach i polach byłby niewidoczny na pastelach) i brak hover na wyłączonym przycisku.

```css
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: var(--font-family);
  font-size: var(--font-body-lg);
  font-weight: var(--weight-regular);
  line-height: var(--leading-body);
  color: var(--text-primary);
  background: var(--aqua);
  -webkit-font-smoothing: antialiased;
}
button, input, select, textarea { font: inherit; }
h1, h2, h3, p { margin: 0; }
h1, h2, h3 {
  font-weight: 400;
  line-height: var(--leading-heading);
  letter-spacing: var(--tracking-heading);
}
h1 { font-size: var(--font-h1); }
h2 { font-size: var(--font-h2); }
h3 { font-size: var(--font-h3); }

/* App shell */
.app-shell { min-height: 100dvh; background: var(--gradient-default); isolation: isolate; }
.app-content {
  width: 100%;
  max-width: var(--content-max-width);
  margin-inline: auto;
  padding: calc(24px + env(safe-area-inset-top)) var(--page-padding)
    calc(88px + env(safe-area-inset-bottom));
}
.section { margin-block-end: var(--section-gap); }
.section-title { margin-block-end: var(--space-4); }

/* Cards */
.card {
  padding: var(--card-padding);
  border: 0;
  border-radius: var(--radius-xl);
  background: var(--surface-soft);
  box-shadow: var(--shadow-card);
}
.card--solid { background: var(--surface-solid); }
.card--glass {
  background: var(--surface-medium);
  backdrop-filter: blur(var(--glass-blur));
  -webkit-backdrop-filter: blur(var(--glass-blur));
}

/* Service grid */
.service-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--card-gap); }
.service-tile {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
  min-height: 140px;
  padding: 16px;
  border: 0;
  border-radius: var(--radius-lg);
  color: var(--text-primary);
  background: var(--surface-soft);
  text-align: left;
  cursor: pointer;
  transition: background var(--duration-normal), transform var(--duration-fast);
}
.service-tile:active { transform: scale(.98); background: var(--surface-medium); }
.service-tile__label { font-size: 16px; line-height: 1.35; overflow-wrap: anywhere; }
.icon-circle {
  width: var(--icon-container);
  height: var(--icon-container);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--black);
  color: var(--white);
}
.icon-circle svg { width: 22px; height: 22px; stroke-width: 1.8; }

/* Buttons */
.btn {
  min-height: var(--control-height);
  padding: 14px 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border: 1px solid transparent;
  border-radius: var(--radius-pill);
  font-size: 16px;
  font-weight: 500;
  line-height: 1.25;
  cursor: pointer;
  transition: background var(--duration-normal), transform var(--duration-fast);
}
.btn--primary { background: var(--action-primary); color: var(--text-inverse); }
.btn--primary:hover:not(:disabled) { background: var(--action-hover); }
.btn--secondary { background: transparent; color: var(--black); border-color: var(--black); }
.btn--full { width: 100%; }
.btn:active:not(:disabled) { transform: scale(.98); }
.btn:disabled { background: var(--action-disabled); color: #414949; cursor: not-allowed; }
.btn-icon { width: 48px; height: 48px; padding: 0; border-radius: 50%; }

/* Inputs */
.field { display: flex; flex-direction: column; gap: 8px; }
.field__label { font-size: 14px; }
.input {
  width: 100%;
  min-height: 56px;
  padding: 16px;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  color: var(--text-primary);
  background: var(--white);
  font-size: 16px;
}
.input::placeholder { color: #737373; }
.input[aria-invalid="true"] { border-color: var(--error); }
.search-input { border-radius: var(--radius-pill); padding-inline-start: 48px; }

/* Grouped lists */
.list-group { padding-inline: 16px; background: var(--surface-medium); border-radius: var(--radius-xl); }
.list-item { display: flex; align-items: center; gap: 12px; min-height: 64px; padding-block: 16px; }
.list-item + .list-item { border-top: 1px solid var(--border-subtle); }
.list-item__content { flex: 1; min-width: 0; }

/* Wallet carousel */
.wallet-carousel {
  display: flex;
  gap: 16px;
  overflow-x: auto;
  scroll-snap-type: x mandatory;
  scrollbar-width: none;
}
.wallet-carousel::-webkit-scrollbar { display: none; }
.wallet-card {
  flex: 0 0 100%;
  scroll-snap-align: center;
  min-height: 420px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  background: var(--surface-strong);
  border-radius: var(--radius-xl);
}
.wallet-card__footer { margin-top: auto; }
.pagination { display: flex; justify-content: center; gap: 6px; padding: 16px; }
.pagination__dot { width: 6px; height: 6px; border-radius: 50%; background: rgb(255 255 255 / 80%); }
.pagination__dot--active { background: var(--black); }

/* Bottom navigation */
.bottom-nav {
  position: fixed;
  inset: auto 0 0;
  z-index: var(--z-navigation);
  min-height: var(--navigation-height);
  padding: 8px 12px calc(8px + env(safe-area-inset-bottom));
  display: flex;
  justify-content: space-around;
  background: var(--black);
  color: var(--white);
}
.bottom-nav__item {
  flex: 1;
  min-height: 48px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  color: inherit;
  background: transparent;
  border: 0;
  text-decoration: none;
  font-size: 11px;
}
.bottom-nav__item svg { width: 24px; height: 24px; }
.bottom-nav__item[aria-current="page"] { font-weight: 600; }

/* Bottom sheet */
.sheet-overlay { position: fixed; inset: 0; z-index: var(--z-overlay); background: rgb(0 0 0 / 35%); }
.bottom-sheet {
  position: fixed;
  inset: auto 0 0;
  z-index: var(--z-sheet);
  max-height: 90dvh;
  overflow-y: auto;
  padding: 12px 24px calc(24px + env(safe-area-inset-bottom));
  border-radius: var(--radius-sheet) var(--radius-sheet) 0 0;
  background: var(--white);
  box-shadow: var(--shadow-sheet);
  animation: sheet-enter var(--duration-slow) var(--ease-enter);
}
.sheet-handle { width: 36px; height: 4px; margin: 0 auto 24px; border-radius: 99px; background: #b5b5b5; }
@keyframes sheet-enter { from { transform: translateY(100%); } to { transform: translateY(0); } }

/* Accessibility */
:focus-visible { outline: 2px solid var(--black); outline-offset: 4px; }
.bottom-nav :focus-visible { outline-color: var(--white); }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: .01ms !important;
    transition-duration: .01ms !important;
    scroll-behavior: auto !important;
  }
}
```

## Struktura frontendu

Układ propozycji (`solution/web/src/`) ma pierwszeństwo; design system mieści się w nim jako `ui/design-system/`.

```text
ui/design-system/
├── tokens/      colors, typography, spacing, radius, motion
├── themes/      sky, mint, lavender, warm
├── components/  Button, IconButton, Card, ServiceTile, WalletCard, TextField,
│                SearchField, ListItem, ListGroup, BottomNavigation, BottomSheet,
│                Carousel, Pagination, StatusMessage, StepIndicator, EmptyState, Skeleton
└── layouts/     AppShell, DashboardLayout, FormLayout, WalletLayout
```

Ekrany referencyjne w opracowaniu: Dashboard, Wallet, Services, Profile, Notifications, Settings. Budujemy tylko to, czego wymaga demo.

## Referencje

- [Spiilka Design Büro](https://spiilka.com/en/projects/diia-app) (oryginalny projekt)
- [Behance: Diia Mobile App](https://www.behance.net/gallery/106106779/Diia-Mobile-App)
- [D1S1](https://d1s1.com/studio/Spiilka/diia-app), [UX Design Awards](https://ux-design-award.com/winners/2023-2-diia-app)
- [android-diia](https://github.com/diia-open-source/android-diia), [pakiet design systemu](https://github.com/diia-open-source/be-pkg-design-system)
- [DiUI](https://github.com/ukrcode/diui) i [diui.org](https://diui.org/) (nieoficjalne, wg opracowania MIT)
- [diia.fedoriv.com](https://diia.fedoriv.com/) (identyfikacja wizualna)
- [Figma Community](https://www.figma.com/community/file/1270778058754270235) (nieoficjalne)
