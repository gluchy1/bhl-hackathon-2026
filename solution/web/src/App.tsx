import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  FloodEngine,
  listPacks,
  loadRegionPack,
  summarizeField,
  type LonLat,
  type PackIndexEntry,
} from "@/sdk";
import { ControlPanel, type PickMode } from "@/components/ControlPanel";
import { Footer } from "@/components/Footer";
import { Legend, LayerSwitcher } from "@/components/LayerSwitcher";
import { MapView } from "@/components/MapView";
import { Section } from "@/components/inputs";
import { FloodStatusChip, RouteResultCard, RouteStatusChip } from "@/components/StatusCards";
import { card, pressable } from "@/components/styles";
import { TelemetryCard } from "@/components/TelemetryCard";
import { TimeBar } from "@/components/TimeBar";
import { PackSwitcher, TopBar } from "@/components/TopBar";
import {
  LIVE_SCENARIO,
  controlsForScenario,
  dCritM,
  defaultControls,
  firstPresetRoute,
  presetRoute,
  profileLabel,
  toFloodInput,
  type Controls,
  type RouteState,
} from "@/lib/controls";
import { num } from "@/lib/format";
import { fetchImgwReading } from "@/lib/imgw";
import { networkBadge, useNetworkState } from "@/lib/network";
import { layerDefs, type LayerId } from "@/lib/overlay";

const PREFERRED_PACK = "nysa-2024";
const NO_ROUTE: RouteState = { start: null, goal: null, presetId: null };

interface Loaded {
  engine: FloodEngine;
  loadMs: number;
}

export function App({ packBase }: { packBase?: string } = {}) {
  const net = useNetworkState();
  const [packs, setPacks] = useState<PackIndexEntry[]>([]);
  const [packId, setPackId] = useState<string | null>(null);
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [failure, setFailure] = useState<{ key: string; message: string } | null>(null);
  const [controls, setControls] = useState<Controls | null>(null);
  const [route, setRoute] = useState<RouteState>(NO_ROUTE);
  const [pickMode, setPickMode] = useState<PickMode>(null);
  const [layer, setLayer] = useState<LayerId>("forecast");
  const [showPois, setShowPois] = useState(false);
  const [imgwBusy, setImgwBusy] = useState(false);
  const [imgwNote, setImgwNote] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);
  const imgwAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    let cancelled = false;
    listPacks(packBase)
      .then((list) => {
        if (cancelled) return;
        setPacks(list);
        setPackId(
          (prev) => prev ?? list.find((p) => p.id === PREFERRED_PACK)?.id ?? list[0]?.id ?? null,
        );
      })
      .catch(
        (e: unknown) =>
          !cancelled &&
          setFailure({
            key: "index",
            message: `Nie udało się wczytać /packs/index.json: ${String(e)}`,
          }),
      );
    return () => {
      cancelled = true;
    };
  }, [packBase, reloadTick]);

  useEffect(() => {
    // Cancel any in-flight IMGW request whenever the active pack changes.
    imgwAbortRef.current?.abort();
    imgwAbortRef.current = null;
    if (!packId) return;
    let cancelled = false;
    const t0 = performance.now();
    loadRegionPack(packId, packBase)
      .then(({ pack, bytes, source }) => {
        if (cancelled) return;
        const engine = new FloodEngine(pack, bytes, source);
        engine.warmUp();
        setLoaded({ engine, loadMs: performance.now() - t0 });
        setControls((prev) => defaultControls(pack, prev ?? undefined));
        setRoute(firstPresetRoute(pack));
        setLayer((l) => (layerDefs(pack).find((d) => d.id === l)?.available ? l : "forecast"));
        setImgwNote(null);
        setFailure(null);
      })
      .catch(
        (e: unknown) =>
          !cancelled &&
          setFailure({
            key: packId,
            message: `Nie udało się wczytać paczki ${packId}: ${String(e)}`,
          }),
      );
    return () => {
      cancelled = true;
    };
  }, [packId, packBase, reloadTick]);

  useEffect(() => () => imgwAbortRef.current?.abort(), []);

  const error =
    failure && (failure.key === "index" || failure.key === packId) ? failure.message : null;
  const packMismatch = packId !== null && loaded?.engine.pack.id !== packId;
  const engine = error && packMismatch ? null : (loaded?.engine ?? null);
  const loading = packId !== null && loaded?.engine.pack.id !== packId && error === null;
  const pack = engine?.pack ?? null;
  const input = useMemo(
    () => (engine && controls ? toFloodInput(controls, engine.terrain.hasGfm) : null),
    [engine, controls],
  );
  const field = useMemo(() => (engine && input ? engine.predict(input) : null), [engine, input]);
  const summary = useMemo(() => (field ? summarizeField(field) : null), [field]);
  const dCrit = controls ? dCritM(controls) : 0.15;
  const comparison = useMemo(
    () =>
      engine && input && route.start && route.goal
        ? engine.compare(input, { start: route.start, goal: route.goal, d_crit_m: dCrit })
        : null,
    [engine, input, route.start, route.goal, dCrit],
  );

  const onPick = useCallback((mode: "start" | "goal", at: LonLat) => {
    setRoute((r) => ({ ...r, [mode]: at, presetId: null }));
    setPickMode(mode === "start" ? "goal" : null);
  }, []);

  const onImgw = async () => {
    if (!pack || !controls) return;
    const gauge = pack.meta.gauge;
    const local = gauge.live_example
      ? ` (ostatni odczyt w paczce: ${gauge.live_example.stage_cm} cm, ${gauge.live_example.measured})`
      : "";
    if (!net.online || !gauge.id) {
      setImgwNote(`Offline — zostaje lokalne wejście${local}`);
      return;
    }
    imgwAbortRef.current?.abort();
    const ac = new AbortController();
    imgwAbortRef.current = ac;
    const timer = window.setTimeout(() => ac.abort(new Error("timeout 8 s")), 8000);
    setImgwBusy(true);
    try {
      const r = await fetchImgwReading(String(gauge.id), ac.signal);
      if (ac.signal.aborted) return;
      setControls((c) =>
        c
          ? {
              ...c,
              scenarioId: LIVE_SCENARIO,
              stageCm: r.stageCm,
              deltaCm: 0,
              rateCmH: 0,
              dataAgeH: r.ageH,
              noReading: false,
            }
          : c,
      );
      setImgwNote(
        `IMGW ${r.station}: ${num(r.stageCm)} cm @ ${r.measured} (wiek ${num(r.ageH, 1)} h; dH/dt = 0, pojedynczy odczyt)`,
      );
    } catch (e) {
      if (ac.signal.aborted && imgwAbortRef.current !== ac) return;
      const reason = ac.signal.aborted
        ? ac.signal.reason instanceof Error
          ? ac.signal.reason.message
          : "przerwano"
        : e instanceof Error
          ? e.message
          : String(e);
      setImgwNote(`IMGW niedostępne (${reason}) — zostaje lokalne wejście`);
    } finally {
      window.clearTimeout(timer);
      if (imgwAbortRef.current === ac) imgwAbortRef.current = null;
      if (!imgwAbortRef.current) setImgwBusy(false);
    }
  };

  const badge = networkBadge(net, engine?.source ?? null);
  const ageH = controls && !controls.noReading ? controls.dataAgeH : null;
  const patch = (p: Partial<Controls>) => setControls((c) => (c ? { ...c, ...p } : c));

  return (
    <div className="flex min-h-dvh flex-col bg-page text-ink split:h-dvh">
      <TopBar
        badge={badge}
        online={net.online}
        onImgw={() => void onImgw()}
        imgwBusy={imgwBusy}
        imgwDisabled={!packId}
        imgwNote={imgwNote}
      />
      <div className="flex flex-1 flex-col split:min-h-0 split:flex-row">
        <main className="flex min-w-0 flex-col split:min-h-0 split:flex-1">
          <LayerSwitcher
            layers={layerDefs(pack)}
            value={layer}
            onChange={setLayer}
            showPois={showPois}
            onShowPois={setShowPois}
          />
          <div className="relative h-[62dvh] min-h-[360px] split:h-auto split:min-h-0 split:flex-1">
            {pack && (
              <MapView
                pack={pack}
                field={field}
                layer={layer}
                showPois={showPois}
                comparison={comparison}
                start={route.start}
                goal={route.goal}
                pickMode={pickMode}
                onPick={onPick}
              >
                <div className="absolute top-3 right-16 left-3 flex flex-col items-start gap-2">
                  <FloodStatusChip stage={field?.stage ?? null} ageH={ageH} />
                  <RouteStatusChip comparison={comparison} />
                </div>
                <div className="absolute bottom-12 left-3 max-w-[calc(100%-1.5rem)]">
                  <Legend layer={layer} uncertain={field?.status === "UNCERTAIN"} />
                </div>
              </MapView>
            )}
            {(loading || error) && (
              <div className="absolute inset-0 grid place-items-center bg-page/70 p-4">
                <div
                  className={`${card} flex max-w-md flex-col items-start gap-3 px-4 py-3 text-sm`}
                >
                  <p>{error ?? `Ładowanie paczki ${packId ?? ""}…`}</p>
                  {error && (
                    <button
                      type="button"
                      className={pressable(true)}
                      onClick={() => {
                        setFailure(null);
                        setReloadTick((t) => t + 1);
                      }}
                    >
                      Spróbuj ponownie
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>
          {controls && (
            <TimeBar value={controls.horizonH} onChange={(v) => patch({ horizonH: v })} />
          )}
        </main>
        <aside
          aria-label="Panel sandboxa"
          className="w-full border-t border-line bg-surface split:w-[380px] split:shrink-0 split:overflow-y-auto split:border-t-0 split:border-l"
        >
          <Section title="Region">
            <PackSwitcher
              packs={packs}
              value={packId}
              onChange={(id) => {
                imgwAbortRef.current?.abort();
                imgwAbortRef.current = null;
                setImgwBusy(false);
                setPackId(id);
                setPickMode(null);
              }}
              disabled={loading}
            />
          </Section>
          {pack && controls ? (
            <>
              <ControlPanel
                pack={pack}
                controls={controls}
                onChange={patch}
                onScenario={(id) =>
                  id !== LIVE_SCENARIO && setControls(controlsForScenario(pack, id, controls))
                }
                stage={field?.stage ?? null}
                route={route}
                pickMode={pickMode}
                onPickMode={setPickMode}
                onPreset={(id) => {
                  setRoute(presetRoute(pack, id) ?? NO_ROUTE);
                  setPickMode(null);
                }}
                onClearRoute={() => {
                  setRoute(NO_ROUTE);
                  setPickMode(null);
                }}
                result={
                  <RouteResultCard
                    comparison={comparison}
                    profile={profileLabel(controls)}
                    horizonH={controls.horizonH}
                    dCritM={dCrit}
                    ageH={ageH}
                    stage={field?.stage ?? null}
                    gaugeInput={
                      controls.noReading
                        ? null
                        : { stageCm: controls.stageCm, deltaCm: controls.deltaCm }
                    }
                  />
                }
              />
              <TelemetryCard
                summary={summary}
                comparison={comparison}
                packBytes={engine?.bytes ?? 0}
                packSource={engine?.source ?? null}
                loadMs={loaded?.loadMs ?? 0}
                network={badge}
              />
            </>
          ) : (
            <div className="space-y-3 px-5 py-5 text-sm text-ink-muted">
              <p>{error ?? "Ładowanie paczki…"}</p>
              {error && (
                <button
                  type="button"
                  className={pressable(true)}
                  onClick={() => {
                    setFailure(null);
                    setReloadTick((t) => t + 1);
                  }}
                >
                  Spróbuj ponownie
                </button>
              )}
            </div>
          )}
        </aside>
      </div>
      <Footer pack={pack} />
    </div>
  );
}
