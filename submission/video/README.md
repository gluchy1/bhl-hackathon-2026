# Demo video — nagranie iPhone + kamerka

Cel: jedno nagranie w OBS → dwa filmy z `make_video.py`:

- `demo-mail.mp4` (~75–90 s): ekran iPhone'a + kamerka + głos, podpisy kroków, plansza start/koniec, < 25 MB (załącznik do maila, preeliminacje).
- `demo-scena.mp4` (~60–90 s): sam ekran telefonu, bez dźwięku, duże podpisy — do slotu demo w finale (komentujesz na żywo).
- `poster.png`: kadr do slajdu w decku.

Surowe nagrania i gotowe MP4 trzymamy **poza Gitem** (`~/Movies/bhl-demo/`).

## 1. Przygotowanie iPhone'a (5 min)

1. Merge [#49](https://github.com/gluchy1/bhl-hackathon-2026/pull/49) i [#50](https://github.com/gluchy1/bhl-hackathon-2026/pull/50) i poczekaj na deploy Pages — inaczej na filmie będzie badge „dev server” i nie działa pinch-zoom.
2. Na iPhonie (online) otwórz <https://gluchy1.github.io/bhl-hackathon-2026/> → Udostępnij → **Do ekranu początkowego**.
3. Otwórz aplikację z ekranu głównego i poczekaj na badge **OFFLINE READY • 0 B network**. Kliknij raz każdą paczkę (Nysa 2024, Warszawa Powiśle).
4. Włącz **Skupienie / Nie przeszkadzać** (bez powiadomień na filmie), jasność 100 %, wyłącz automatyczną blokadę na czas nagrania.
5. Wyczyść ekran główny tak, żeby ikona aplikacji była na pierwszym ekranie.
6. Podłącz kablem do Maca → „Ufaj temu komputerowi”.

## 2. OBS — jedna scena (5 min)

Ustawienia → Wideo: **Bazowa i wyjściowa 1920×1080, 30 FPS**.
Ustawienia → Wyjście → Nagrywanie: format **mkv** (przetrwa crash), koder **Apple VT H264 Hardware**, jakość wysoka, ścieżka `~/Movies/bhl-demo`.
Ustawienia → Audio: Mikrofon = **MacBook Air Microphone**, Dźwięk pulpitu = **wyłączony**.

Scena `Demo`, źródła od dołu:

| Źródło | Typ | Transformacja (PPM → Przekształć → Edytuj) |
|---|---|---|
| `Tło` | Źródło koloru `#F5F5EF`, 1920×1080 | pozycja 0,0 |
| `iPhone` | Urządzenie przechwytywania wideo → iPhone | pozycja **140, 40**; typ ramki „Skaluj do wewnętrznych granic”; rozmiar ramki **480 × 1000**; wyrównanie w ramce: środek |
| `Kamera` | Urządzenie przechwytywania wideo → **EOS Webcam Utility** | pozycja **720, 40**; „Skaluj do wewnętrznych granic”; rozmiar ramki **1160 × 653** |

Pas `720–1880 × 720–1040` (pod kamerą) zostaw pusty — tam skrypt wstawia podpisy.
Kamera: twarz w górnej 1/3 kadru, światło z przodu, Canon ustawiony poziomo. Mikrofon MacBooka max ~50 cm od ust, laptop na stabilnym blacie (nie stukaj w niego).

Kontrola: w mikserze audio mów normalnie — wskaźnik ma dochodzić do żółtego (≈ −12 dB), nie do czerwonego.

## 3. Scenariusz (~75 s, mów spokojnie)

Zacznij od **klaśnięcia w kadrze** (znacznik startu), 2 s ciszy, potem:

| # | Ekran telefonu | Co mówisz |
|---|---|---|
| 1 | Ekran główny → Centrum sterowania → **tryb samolotowy ON** (pokaż ikonę ✈) | „Wyłączam całą łączność. Zero sieci, jak po awarii GSM w powodzi.” |
| 2 | Tap w ikonę aplikacji → badge OFFLINE READY | „Aplikacja i paczka regionu są w telefonie. Paczka Nysa 2024 waży poniżej 5 MB.” |
| 3 | Nysa 2024, preset korytarza flotowego; szara linia z `✕` vs czarna linia | „Szara linia to zwykła nawigacja — wjeżdża w odcinki zalane. Czarna to nasz Flood-Aware A\*: omija wodę.” |
| 4 | Suwak **+ΔH** w górę, horyzont **T+6h** | „Podnoszę poziom wody i patrzę sześć godzin do przodu. Pole prognozy rośnie, trasa liczy się od nowa w milisekundach, offline.” |
| 5 | Profil **Osobowy 15 cm → Ciężarowy 45 cm** | „Ciężarówka przejedzie głębszą wodę niż osobówka, więc ma mniej odcinków oznaczonych jako uwaga czy zablokowane.” |
| 6 | Dalej +ΔH → **NO_SAFE_ROUTE** | „A gdy cel jest odcięty, silnik jawnie odmawia. Nie zgaduje.” |
| 7 | Warstwa **Satelita EMSR756**, potem **Warszawa Powiśle** | „Tu prawdziwa mapa satelitarna z 2024 na naszej prognozie. I ten sam silnik na nowym regionie — Warszawa.” |
| 8 | Patrzysz w kamerę | „Offline Flood Engine SDK. Startup Tesla.” |

Liczby mów tylko te ze scenariusza (pochodzą z [pitch.md](../pitch.md) / approved claims). Zrób **2–3 podejścia** w jednym pliku albo osobno — wybiorę najlepsze.

## 4. Montaż

```bash
python3 submission/video/make_video.py ~/Movies/bhl-demo/NAGRANIE.mkv \
  --start 3.2 --end 81.5 --captions submission/video/captions.tsv
```

Wyniki: `~/Movies/bhl-demo/out/`. `--start/--end` i czasy w `captions.tsv` (względem `--start`) ustawia Claude po obejrzeniu nagrania; `--phone-rect x,y,w,h` nadpisuje autodetekcję ekranu telefonu.
