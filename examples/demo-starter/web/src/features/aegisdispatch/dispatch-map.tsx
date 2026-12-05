import type { DispatchMap, DispatchRoute, RoadUpdate } from "@/api/generated/api.schemas";

export function DispatchMapView({
  graph,
  route,
  updates,
}: {
  graph: DispatchMap;
  route: DispatchRoute | null;
  updates: RoadUpdate[];
}) {
  const lats = graph.nodes.map((node) => node.lat);
  const lons = graph.nodes.map((node) => node.lon);
  const minLat = Math.min(...lats);
  const maxLat = Math.max(...lats);
  const minLon = Math.min(...lons);
  const maxLon = Math.max(...lons);
  const points = new Map(
    graph.nodes.map((node) => [
      node.id,
      {
        x: 45 + (390 * (node.lon - minLon)) / (maxLon - minLon),
        y: 58 + (186 * (maxLat - node.lat)) / (maxLat - minLat),
      },
    ]),
  );
  const blocked = new Set(
    updates.filter((update) => update.blocked).map((update) => update.road_id),
  );
  const active = new Set(route?.road_ids);
  const origin = points.get(graph.origin)!;
  const hospital = points.get(graph.hospital)!;

  return (
    <figure className="overflow-hidden rounded-xl border border-slate-700 bg-slate-950">
      <svg viewBox="0 0 480 278" className="w-full" role="img" aria-label="Schemat dróg na Powiślu">
        <defs>
          <pattern id="dispatch-grid" width="24" height="24" patternUnits="userSpaceOnUse">
            <path d="M24 0H0V24" fill="none" stroke="#1e293b" />
          </pattern>
        </defs>
        <rect width="480" height="278" fill="url(#dispatch-grid)" />
        {graph.roads.map((road) => {
          const a = points.get(road.start)!;
          const b = points.get(road.end)!;
          const closed = blocked.has(road.id);
          const x = (a.x + b.x) / 2;
          const y = (a.y + b.y) / 2;
          return (
            <g key={road.id}>
              <title>
                {road.label}
                {closed ? ", zamknięta" : active.has(road.id) ? ", na trasie" : ""}
              </title>
              <line
                x1={a.x}
                y1={a.y}
                x2={b.x}
                y2={b.y}
                stroke={closed ? "#fda4af" : active.has(road.id) ? "#5eead4" : "#64748b"}
                strokeWidth={closed || active.has(road.id) ? 5 : 2}
                strokeDasharray={closed ? "6 7" : undefined}
                strokeLinecap="round"
              />
              {closed && (
                <g transform={`translate(${x} ${y})`}>
                  <circle r="10" fill="#4c0519" stroke="#fda4af" strokeWidth="2" />
                  <path d="m-4-4 8 8m0-8-8 8" stroke="#fecdd3" strokeWidth="2" />
                </g>
              )}
            </g>
          );
        })}
        <circle cx={hospital.x} cy={hospital.y} r="5" fill="#f8fafc" />
        <text
          x={hospital.x}
          y={hospital.y - 16}
          textAnchor="middle"
          fill="#f8fafc"
          fontSize="16"
          fontWeight="600"
        >
          Dawny Szpital Solec
        </text>
        <circle cx={origin.x} cy={origin.y} r="5" fill="#f8fafc" />
        <text
          x={origin.x}
          y={origin.y + 24}
          textAnchor="end"
          fill="#f8fafc"
          fontSize="16"
          fontWeight="600"
        >
          The Tides
        </text>
      </svg>
      <figcaption className="flex flex-wrap justify-between gap-2 border-t border-slate-800 px-3 py-2 text-xs">
        <span className="text-teal-200">Linia ciągła: wybrana trasa</span>
        <span className="text-rose-200">× Przerywana: blokada</span>
        <a href="https://www.openstreetmap.org/copyright" className="text-slate-300 underline">
          © OpenStreetMap contributors (ODbL)
        </a>
      </figcaption>
    </figure>
  );
}
