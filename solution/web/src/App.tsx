import { useCallback, useEffect, useMemo, useState } from "react";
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
import { FloodStatusChip, RouteStatusCard } from "@/components/StatusCards";
import { TelemetryCard } from "@/components/TelemetryCard";
import { TopBar } from "@/components/TopBar";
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
  }, [packBase]);

  useEffect(() => {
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
  }, [packId, packBase]);

  const engine = loaded?.engine ?? null;
  const error =
    failure && (failure.key === "index" || failure.key === packId) ? failure.message : null;
  const loading = packId !== null && engine?.pack.id !== packId && error === null;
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
    setImgwBusy(true);
    try {
      const r = await fetchImgwReading(String(gauge.id), AbortSignal.timeout(8000));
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
      setImgwNote(
        `IMGW niedostępne (${e instanceof Error ? e.message : String(e)}) — zostaje lokalne wejście`,
      );
    } finally {
      setImgwBusy(false);
    }
  };

  const badge = networkBadge(net, engine?.source ?? null);

  return (
    <div className="flex h-dvh flex-col bg-slate-950 text-slate-200">
      <TopBar
        packs={packs}
        packId={packId}
        onPack={(id) => {
          setPackId(id);
          setPickMode(null);
        }}
        loading={loading}
        badge={badge}
        online={net.online}
        onImgw={() => void onImgw()}
        imgwBusy={imgwBusy}
        imgwNote={imgwNote}
      />
      <div className="flex min-h-0 flex-1">
        <aside className="w-[300px] shrink-0 overflow-y-auto border-r border-slate-800 bg-slate-950">
          {pack && controls ? (
            <ControlPanel
              pack={pack}
              controls={controls}
              onChange={(patch) => setControls((c) => (c ? { ...c, ...patch } : c))}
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
            />
          ) : (
            <p className="p-4 text-xs text-slate-500">{error ?? "Ładowanie paczki…"}</p>
          )}
        </aside>
        <main className="flex min-w-0 flex-1 flex-col">
          <LayerSwitcher
            layers={layerDefs(pack)}
            value={layer}
            onChange={setLayer}
            showPois={showPois}
            onShowPois={setShowPois}
          />
          <div className="relative min-h-0 flex-1">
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
                <div className="absolute top-3 left-3 flex max-w-[70%] flex-col items-start gap-2">
                  <FloodStatusChip stage={field?.stage ?? null} />
                  <RouteStatusCard
                    comparison={comparison}
                    profile={controls ? profileLabel(controls) : ""}
                    horizonH={controls?.horizonH ?? 0}
                  />
                </div>
                <div className="absolute bottom-12 left-3">
                  <Legend layer={layer} />
                </div>
              </MapView>
            )}
            {(loading || error) && (
              <div className="absolute inset-0 grid place-items-center bg-slate-950/60">
                <p className="rounded border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-300">
                  {error ?? `Ładowanie paczki ${packId ?? ""}…`}
                </p>
              </div>
            )}
          </div>
        </main>
        <aside className="w-[360px] shrink-0 overflow-y-auto border-l border-slate-800 bg-slate-950">
          <TelemetryCard
            summary={summary}
            comparison={comparison}
            packBytes={engine?.bytes ?? 0}
            packSource={engine?.source ?? null}
            loadMs={loaded?.loadMs ?? 0}
            dCritM={dCrit}
          />
        </aside>
      </div>
      <Footer pack={pack} />
    </div>
  );
}
