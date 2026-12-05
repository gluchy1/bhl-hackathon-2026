# Wytyczne frontend: map-first sandbox

Dotyczy UI sandboxa Offline Flood Engine SDK. Zakres produktu, stany odmowy i progi należą do [briefu](../../prep/brief.md), architektura i stack do [methods](../../prep/methods.md). Gdy token trafi do kodu, kod jest źródłem prawdy.

## Kierunek

Narzędzie dla developera i dyspozytora na laptopie lub rzutniku. Z języka Diia bierzemy **monochromatyczny chrome**: czarne przyciski, duża regularna typografia, minimalne ramki i cienie. Pastelowych gradientów nie używamy, bo konkurowałyby z wodą i trasami. **Kolor jest zarezerwowany dla mapy i statusów.**

- Jasne, płaskie, neutralne tło; pełne (nieprzezroczyste) panele.
- Bez alarmowych banerów, niebieskich przycisków primary, `backdrop-filter`, zbędnych ozdobników.
- Własny branding; bez godeł, logo i reprodukcji dokumentów.
- Interfejs nigdy nie używa słowa „safe” ani „bezpieczna”.

## Układ

Pełny viewport, bez bottom nav i ekranów portfelowych.

| Obszar | Zawartość |
|---|---|
| Mapa (większość ekranu) | Canvas: wektory packa, warstwa wody, trasy, legenda, suwak `T+0..T+24h` |
| Panel boczny (ok. 360px) | Wybór packa, profil pojazdu, korytarz, porównanie baseline i flood-aware A\*, status trasy, wiek danych |
| Karta telemetrii SDK | `computeMs`, `routeMs`, stan sieci |

Poniżej ok. 900px panel schodzi pod mapę. Preset korytarza uruchamia porównanie jednym kliknięciem.

## Tokeny (Tailwind `@theme`)

Wartości kolorów mapy to propozycja, nieprzetestowana w przeglądarce.

| Token | Wartość | Użycie |
|---|---|---|
| `--color-page` | `#f5f5ef` | Tło |
| `--color-surface` | `#ffffff` | Panele, karty, pola |
| `--color-ink` | `#000000` | Tekst, przyciski primary |
| `--color-ink-muted` | `#444444` | Tekst pomocniczy |
| `--color-control-border` | `#767676` | Krawędzie pól i uchwytów (min. 3:1) |
| `--color-caution` | `#8a5700` | `CAUTION`, `UNCERTAIN` |
| `--color-blocked` | `#a31b1b` | `BLOCKED`, `NO_SAFE_ROUTE` |
| `--color-baseline` | `#595959` | Trasa naiwnego A\* |
| `--color-water-p10` | `#08519c` | Najwęższy zasięg wody |
| `--color-water-p50` | `#4292c6` | Prognoza bazowa |
| `--color-water-p90` | `#9ecae1` | Pasmo niepewności, kreskowane |
| `--font-sans` | Manrope | Cały interfejs |
| `--radius-control` / `--radius-card` | `9999px` / `16px` | Przyciski / karty |
| `--spacing` | `4px` | Baza siatki |

Typografia: nagłówek 24px, sekcja 20px, tekst 16px, pomocniczy 14px, podpis 12px; waga 400, przyciski 500. Liczby telemetrii z `tabular-nums`.

## Mapa i statusy

Status nigdy nie zależy od samego koloru. Linie tras mają białą obwódkę, żeby były czytelne na wodzie.

| Stan | Linia na mapie | Tekst w panelu |
|---|---|---|
| `CLEAR` | czarna ciągła | „CLEAR: brak sygnału w naszych danych” |
| `CAUTION` | `caution`, długie kreski | „CAUTION” i powód |
| `BLOCKED` | `blocked`, krótkie kreski i znak ✕ | „BLOCKED” i powód |
| Baseline | `baseline`, kropkowana | „Naive A\*” |
| `NO_SAFE_ROUTE` | brak trasy flood-aware | Kod stanu i wyjaśnienie w miejscu wyniku |
| `UNCERTAIN` | warstwa prognozy kreskowana | Kod stanu, wiek i przyczyna |

`CLEAR` celowo nie jest zielony, bo zieleń czyta się jako gwarancję.

## Komponenty

- **Button:** pigułka; primary czarny z białym tekstem, secondary z czarną ramką; hover tylko gdy aktywny.
- **Select, input, slider:** biała powierzchnia, ramka `control-border`, widoczna etykieta.
- **Karta:** biała, bez cienia; używana dla wyniku trasy i telemetrii.
- Wysokość kontrolek 40–48px; obszar dotykowy na wąskim ekranie min. 48px.

## Dostępność i offline

- WCAG AA: tekst 4.5:1, elementy nietekstowe 3:1.
- Tekst w kolorach statusów tylko na `surface` lub `page`, nigdy na mapie bez białego tła.
- `:focus-visible`: czarny obrys 2px z odstępem; pełna obsługa klawiatury; `prefers-reduced-motion`.
- Animacje krótkie (120–220ms), bez sprężyn; przeliczenie mapy bez animacji.
- Manrope self-hosted z bundla (np. `@fontsource-variable/manrope`); żadnych CDN, Google Fonts ani kafelków.

## Inspiracja

Opracowanie dostarczone przez zespół 2026-12-05 to autorska rekonstrukcja, nie oficjalny eksport Diia; linków nie weryfikowaliśmy: [projekt Spiilka](https://spiilka.com/en/projects/diia-app), [android-diia](https://github.com/diia-open-source/android-diia).
