# 05 — Innovative stack: what is novel but still shippable (state as of 2026-12-05; sources verified 2026-12-05)

Research only. Baseline today: `examples/demo-starter` (FastAPI + uv/mise + React/Vite/TanStack/Orval/Tailwind, with an offline backtest harness) and [`prep/methods.md`](../methods.md) (offline PWA, our own LWW-Set/PN-Counter CRDT, CBOR deltas, QR courier, OSM A*, load-shedding solver). Four parallel sub-agents looked at local-first sync, on-device AI, agentic/MCP and geo/sim/verifiable tech. N = novelty for the jury (1–5). Build times are guesses for 1 person.

**Core judgement:** the 20% "resilience" criterion actively penalises cloud dependency. The novel parts must therefore be **offline-native**: the transport, the proofs and the explanations. AI and agents stay *optional layers* on a deterministic core.

## 1. Local-first sync and zero-network transports

| Option | N | Risk | Build | Fit | Verdict |
|---|---|---|---|---|---|
| Our own LWW-Set + PN-Counter + CBOR deltas | 3 | low | 4–6h | full control of the 60–90 B claim | **Keep** |
| Yjs (~25 KB gz, [bench](https://github.com/zxch3n/crdt-benchmarks)) + pycrdt ([PyPI](https://pypi.org/project/pycrdt/)) | 2 | low | 3–5h | good | Only if we need rich text |
| Automerge 3 ([blog](https://automerge.org/blog/automerge-3/)) / Loro 1.0 ([blog](https://loro.dev/blog/v1.0)) | 2–3 | med | 5–8h | weak Python bindings | Skip |
| Zero, Electric, PowerSync, Jazz | 1–2 | high | 8h+ | need Postgres or a cloud server. Zero needs `zero-cache` ([docs](https://zero.rocicorp.dev/llms-full.txt)); Electric Cloud shut down 2026-09 ([RxDB](https://rxdb.info/articles/alternatives/electricsql-alternative.html)) | **Avoid** |
| Replicache (maintenance mode, [site](https://replicache.dev/)), Triplit (moved into Supabase, [blog](https://supabase.com/blog/triplit-joins-supabase)) | 1 | — | — | — | Avoid |
| **Animated fountain-code QR** (`luby-transform` [npm](https://npmjs.com/package/luby-transform), `qrloop` [npm](https://npmjs.com/package/qrloop)) | **5** | low–med | 4–6h | pure TS | **Top pick**: the receiver can start scanning at any frame and loss-tolerance is visible on stage |
| **Data-over-sound (ggwave)**, ~8–16 B/s with Reed-Solomon error correction, WASM ([README](https://cdn.jsdelivr.net/gh/ggerganov/ggwave@master/README.md)) | **5** | med (noise, mic permission) | 3–4h | JS | Fits a single ~70 B delta or a "resync needed" beacon |
| WebRTC over LAN with manual SDP exchange via QR ([QWBP](https://magarcia.github.io/qwbp/spec.html)) | 4 | **high** (mDNS/ICE breakage, [W3C #2945](https://github.com/w3c/webrtc-pc/issues/2945)) | 6–10h | — | Stretch only |
| Web Bluetooth / Web NFC | 3 | high: no iOS Safari ([caniuse](https://caniuse.com/web-bluetooth), [caniuse](https://caniuse.com/webnfc)) | — | — | Avoid as the main path |
| Meshtastic LoRa (Web Serial/BLE, Chromium only, [docs](https://meshtastic.org/docs/development/js/)) | 5 | high (hardware, Software track) | 6–10h | — | Mention only as roadmap |

PWA energy APIs:
- **Wake Lock** works cross-browser ([caniuse](https://caniuse.com/wake-lock)).
- **Background Sync** is not on Safari ([caniuse](https://caniuse.com/wf-background-sync)).
- **Battery Status** is missing on Firefox and Safari ([caniuse](https://caniuse.com/battery-status)).
- **Compute Pressure** is Chrome 125+ only ([web.dev](https://web.dev/blog/web-platform-05-2024)).
- Use feature detection, and build the "battery saver" mode on whichever of these exist.

## 2. On-device / edge AI

- **WebGPU:**
  - On by default in Safari on iOS/macOS 26.
  - Chrome Android needs Android 12+ and a Qualcomm or ARM GPU.
  - Firefox Android is still behind a flag ([gpuweb status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)).
  - Always ship a WASM fallback.
- **transformers.js v4** has a rewritten WebGPU backend ([HF](https://huggingface.co/blog/transformersjs-v4)); 4.3 added Safari 26 and structured output.
- **multilingual-e5-small** is 118 MB as int8 ONNX ([files](https://huggingface.co/Xenova/multilingual-e5-small/tree/main/onnx)). It handles Polish, so it can embed reports for duplicate clustering. N3–4, low risk, 3–5h.
  - Caveat: 118 MB is too heavy for every citizen phone. Run it on the HQ or a precached dispatcher tablet.
- **Bielik-1.5B-v3 Instruct** (Apache-2.0, Polish, [HF](https://huggingface.co/speakleash/Bielik-1.5B-v3.0-Instruct)) runs on Ollama ([Ollama](https://ollama.com/SpeakLeash/bielik-1.5b-v3.0-instruct)). Use it for JSON-schema form filling. N4 (Polish pride), low risk on a laptop.
- **Speech:**
  - Moonshine has **no Polish** ([paper](https://arxiv.org/html/2509.02523v1)).
  - Whisper-base in the browser is ~200 MB ([whisper-web](https://github.com/xenova/whisper-web)), and its Polish quality is unverified.
  - Better: faster-whisper/whisper.cpp small on the HQ laptop.
  - Alternative: Parakeet v3 covers 25 EU languages ([NVIDIA](https://perspectives.nvidia.com/nemotron-speech/task/faq/what-are-the-most-production-ready-open-speech-recognition-models-for-european-l/)).
- **Gemma 4 E2B/E4B** (multimodal, 2.58/3.65 GB, [Google](https://ai.google.dev/edge/litert-lm/models/gemma-4)) suits HQ-box photo plausibility checks, not phones.
- **Chrome built-in AI / Gemini Nano** is a trap: desktop only, needs 22 GB free disk, and lists no Polish I/O ([requirements](https://developer.chrome.com/docs/ai/get-started), [status](https://developer.chrome.com/docs/ai/built-in-apis)).
- **Energy:**
  - 0.26–0.67 J/token on phones ([PowerInfer-2](https://arxiv.org/pdf/2406.06282)).
  - 20 chats drained 6–25% of battery ([MNN-AECS](https://arxiv.org/html/2506.19884v1)).
  - So no LLMs on phones. One "HQ box" laptop serves the AI and the phones stay thin. That framing itself serves the energy criterion.

## 3. Agentic architectures

- **Claude Agent SDK** (Python, in-process `@tool` MCP servers, [docs](https://code.claude.com/docs/en/agent-sdk/custom-tools)) needs an API key, so it is cloud-only. N2.
- **Managed Agents** (public beta 2026-04-08, hosted harness, [blog](https://claude.com/blog/claude-managed-agents)) contradicts "no cloud". **Avoid.**
- **Computer use** (GA toolset, [docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool.md)) has no role in an offline crisis app.
- **MCP:**
  - The stable spec is **2026-07-28**: stateless core, an extensions framework, official MCP Apps (UI in iframes) and Tasks ([MCP blog](https://blog.modelcontextprotocol.io/posts/2026-07-28/), [MCP Apps](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/)).
  - FastMCP v3 is the Python server framework; pin 3.x because 4.0 is in beta ([changelog](https://gofastmcp.com/docs/v3/changelog.md)).
  - **Expose our solver/router as an MCP server over LAN/stdio.** N3–4, low risk, 3–4h, native Python. It lets any agent query the crisis engine with zero internet.
- **A2A** v1.0 now lives under the Linux Foundation's Agentic AI Foundation ([AAIF](https://aaif.io/blog/a2a-joins-aaif)). Overkill; skip.
- **LLM-Modulo (the LLM proposes, the solver verifies)** is grounded in Kambhampati et al. ([arXiv 2402.01817](https://arxiv.org/abs/2402.01817)). N4, ~5h. It is the best story for an AI-sceptical jury.
- **Red-team agent:** generate spam/fake/duplicate reports *in advance* and replay them offline to plot trust-filter precision. N4, ~4h.
- **Degradation ladder:** CLOUD (Claude) → LOCAL (Ollama) → NONE (pure solver), shown as a link badge.
  - Ollama tool calling is fragile in multi-step loops ([NVIDIA](https://docs.nvidia.com/nemoclaw/inference/tool-calling-reliability.md)).
  - So the local tier only fills arguments or summarises.
- **Jury perception:** I found no systematic study; the evidence is anecdotal ([TechTimes 2026](https://www.techtimes.com/articles/319046/20260625/spring-2026-hackathon-tested-ai-projects-through-product-review.htm)). Judges probed what the AI sees and whether its output traces back to a record. A thin chat wrapper is a liability.

## 4. Geo, simulation and verifiable/explainable

- **Offline map:**
  - **PMTiles + MapLibre** (Protomaps): `pmtiles extract` by bounding box, with max zoom as the size lever ([docs](https://docs.protomaps.com/pmtiles/cli)). N3, low risk, 2–3h.
  - Powiśle at z≤15 should be "a few MB" (a guess; check with `--dry-run`).
- **Routing:** our own graph with A* via `ngraph.path`, whose `blocked` callback handles flooded edges ([repo](https://github.com/anvaka/ngraph.path)). No maintained OSRM/Valhalla WASM build exists ([OSM wiki](https://wiki.openstreetmap.org/wiki/OSRM)).
- **Not ready:**
  - MapLibre WebGPU is still on the roadmap ([roadmap](https://maplibre.org/roadmap/maplibre-gl-js/graphics-modernization)).
  - DuckDB-WASM fetches its extensions at runtime ([docs](https://duckdb.org/docs/current/clients/wasm/extensions)), which breaks offline use.
- **Deterministic simulation testing**, in the style of TigerBeetle's VOPR ([docs](https://docs.tigerbeetle.com/about/vopr)):
  - A seeded simulator drops, reorders and partitions packets between N virtual tablets and asserts CRDT convergence plus the priority invariants (OIOM wins).
  - It slots into our existing `mise run backtest` harness. Add Hypothesis stateful tests ([docs](https://hypothesis.readthedocs.io/en/latest/stateful.html)) or fast-check ([race](https://fast-check.dev/docs/advanced/race-conditions)).
  - N5 at a student hackathon (a guess), med risk, 5–6h. It produces numbers for [`solution/docs/data.md`](../../solution/docs/data.md).
- **Load-shedding LP:** HiGHS via `scipy.optimize.linprog` (the [HiGHS](https://wikipedia.com/wiki/HiGHS_optimization_solver) default since SciPy 1.6) or [highs-js](https://github.com/coder0xff/highs-js) in the browser.
  - **The dual values (`marginals`) give a "why this was shed" explanation.**
  - Avoid Pyodide: the core is ~6.4 MB and SciPy is ~12.6 MB ([roadmap](https://pyodide-ryanking13.readthedocs.io/en/stable/project/roadmap.html), [anaconda](https://anaconda.org/pyodide/scipy)).
- **Verifiable:**
  - WebCrypto Ed25519 is in Chrome 137+, Firefox 129+ and Safari 17+ ([caniuse](https://caniuse.com/mdn-api_subtlecrypto_sign_ed25519)).
  - Add a hash-chained / Merkle append-only log, transparency-log style ([tile logs](https://transparency.dev/articles/tile-based-logs/)), with signed situation reports. N4, 3–4h.
  - Add a **time-travel slider** that replays the event log (N4, 3h).

## 5. Stack blueprints

**A. "Proof-carrying offline mesh"** (lowest risk, max resilience score; fits AegisDispatch, TarczaPass and TriageMesh)
```
[Phone PWA]──IndexedDB signed hash-chain log (Ed25519 WebCrypto)
   │  CRDT deltas (CBOR ~70 B)
   ├─► animated fountain-QR ─►[Phone/Tablet B]   (0% network)
   ├─► ggwave "resync beacon" (sound)
   └─► HTTP when link returns ─►[FastAPI relay] ─ merge + verify chain
[Map] PMTiles (Powiśle) + MapLibre + ngraph A* (blocked edges) + "why this route"
[mise run backtest] = VOPR-style seeded partition sim → convergence %, bytes/update
UI: time-travel slider over the event log; Conflict Audit Diff
```

**B. "Solver-verified HQ copilot"** (adds an agentic/AI story without cloud dependency; fits LifeClock, PulseGrid and AegisDispatch)
```
Field phones (thin, blueprint A) ──sync──► [HQ laptop box]
  FastAPI ─┬─ deterministic solver (HiGHS LP / A*)  ◄── authority, tier 0
           ├─ FastMCP 3.x server exposing solver tools (LAN/stdio)
           ├─ Ollama: Bielik-1.5B JSON-schema form fill; e5-small dedup   tier 1
           └─ Claude API (only if link) drafts plans → solver verifies   tier 2
  UI badge: LINK CLOUD/LOCAL/NONE; plan always valid; LP duals → "why shed X"
  Offline red-team corpus (pre-generated) → trust-filter precision chart
```

**C. "Voice-to-ticket in a blackout"** (a UX wow add-on to B)
```
Phone records 10 s Polish voice → audio packet (via sync or QR) → HQ faster-whisper small
 → Bielik JSON {type, location, people, urgency} → 1-tap confirm → dedup cluster on map
```
Risks: Polish speech-recognition accuracy (unverified, so test in hour 1), and audio size over QR is impractical, so send audio over LAN only.

## 6. What NOT to do (hype traps)
- **Anything that needs a hosted sync or agent backend:** Managed Agents, Zero, Electric, PowerSync, Jazz.
- **Multi-GB LLMs on phones** (WebLLM, Gemma in the browser) and **Chrome Gemini Nano** (desktop only, no Polish).
- **Web Bluetooth, Web NFC or WebRTC LAN as the main transport:** they break on a juror's iPhone.
- **WebGPU maps, DuckDB-WASM, Pyodide, OSRM/Valhalla WASM:** not ready, or MB-scale payloads that contradict "minimize transfer".
- **Multi-step agent loops on a local model, A2A, computer use, "citizen-agent swarms":** unreproducible on stage.
- **An LLM in the critical path:** every decision must stay valid with AI off.

## Recommendations for our team
1. **Lock blueprint A as the core** for whichever idea wins. Give the fountain-code QR and the VOPR-style partition simulator a dedicated owner; they are our strongest "innovation and resilience" evidence and feed [`solution/docs/data.md`](../../solution/docs/data.md).
2. **Add blueprint B's tier 0/1 only after A's end-to-end demo works.** FastMCP solver server first (3–4h, pure Python), then Ollama Bielik. Treat Claude tier 2 as optional pitch garnish.
3. **Make explainability visible:** "why this route / why this shed" plus the time-travel slider. These are cheap points for UX and innovation.
4. **Spike risky items in the first hour:** fountain-QR scan rate on two real phones (one iPhone), ggwave in a noisy hall, PMTiles extract size, and Polish Whisper quality if we go for C.
5. **Keep the stack inside demo-starter conventions** (FastAPI analyses + mise tasks). Add new external models and datasets (Bielik, e5, PMTiles/OSM) to [`submission/data-ledger.md`](../../submission/data-ledger.md) in the same PR.
