import type {
  DispatchMap,
  DispatchRoad,
  DispatchRoute,
  RoadUpdate,
} from "@/api/generated/api.schemas";

function compareUpdate(a: RoadUpdate, b: RoadUpdate) {
  return (
    a.authority - b.authority ||
    a.clock - b.clock ||
    Number(a.blocked) - Number(b.blocked) ||
    a.replica - b.replica
  );
}

export function mergeUpdates(...replicas: RoadUpdate[][]): RoadUpdate[] {
  const winners = new Map<number, RoadUpdate>();
  for (const updates of replicas) {
    for (const update of updates) {
      const current = winners.get(update.road_id);
      if (!current || compareUpdate(update, current) > 0) winners.set(update.road_id, update);
    }
  }
  return [...winners.values()].toSorted((a, b) => a.road_id - b.road_id);
}

export function decodeCourier(text: string, roads: DispatchRoad[]): RoadUpdate[] {
  if (!/^[\w-]{3,1703}$/.test(text)) throw new Error("Pakiet nie jest w formacie Base64URL.");
  const bytes = atob(text.replaceAll("-", "+").replaceAll("_", "/"));
  const fields = Uint8Array.from(bytes, (char) => char.charCodeAt(0));
  if (fields[0] !== 1 || fields.length !== 2 + fields[1] * 5) {
    throw new Error("Nieznana wersja lub rozmiar pakietu.");
  }
  const known = new Set(roads.map((road) => road.id));
  const updates: RoadUpdate[] = [];
  for (let i = 2; i < fields.length; i += 5) {
    const [road_id, flags, replica, high, low] = fields.subarray(i, i + 5);
    const clock = high * 256 + low;
    if (
      !known.has(road_id) ||
      flags > 3 ||
      !replica ||
      !clock ||
      road_id <= (updates.at(-1)?.road_id ?? 0)
    ) {
      throw new Error("Pakiet zawiera błędny wpis.");
    }
    updates.push({
      road_id,
      blocked: Boolean(flags & 1),
      authority: flags & 2 ? 1 : 0,
      replica,
      clock,
    });
  }
  return updates;
}

export function findRoute(graph: DispatchMap, updates: RoadUpdate[]): DispatchRoute | null {
  const nodes = new Map(graph.nodes.map((node) => [node.id, node]));
  const goal = nodes.get(graph.hospital)!;
  const blocked = new Set(
    mergeUpdates(updates)
      .filter((u) => u.blocked)
      .map((u) => u.road_id),
  );
  const radians = (deg: number) => (deg * Math.PI) / 180;
  function estimate(id: string) {
    const from = nodes.get(id)!;
    const a =
      Math.sin(radians(goal.lat - from.lat) / 2) ** 2 +
      Math.cos(radians(from.lat)) *
        Math.cos(radians(goal.lat)) *
        Math.sin(radians(goal.lon - from.lon) / 2) ** 2;
    return Math.floor((12_742_000 * Math.asin(Math.sqrt(Math.min(1, a)))) / graph.max_speed_mps);
  }

  const queue = [{ id: graph.origin, seconds: 0, estimate: estimate(graph.origin) }];
  const best = new Map([[graph.origin, 0]]);
  const previous = new Map<string, { id: string; road: number }>();
  while (queue.length) {
    // The local exercise graph is small enough to use a sorted queue.
    queue.sort(
      (a, b) =>
        b.estimate - a.estimate ||
        b.seconds - a.seconds ||
        (b.id > a.id ? 1 : b.id < a.id ? -1 : 0),
    );
    const { id, seconds } = queue.pop()!;
    if (seconds !== best.get(id)) continue;
    if (id === graph.hospital) {
      const path = [id];
      const roads = [];
      for (let prev = previous.get(id); prev; prev = previous.get(prev.id)) {
        path.push(prev.id);
        roads.push(prev.road);
      }
      return { nodes: path.reverse(), road_ids: roads.reverse(), seconds };
    }
    for (const road of graph.roads) {
      if (blocked.has(road.id)) continue;
      const target =
        road.start === id
          ? road.end
          : road.end === id && road.two_way !== false
            ? road.start
            : null;
      if (!target) continue;
      const arrival = seconds + road.seconds;
      if (arrival >= (best.get(target) ?? Infinity)) continue;
      best.set(target, arrival);
      previous.set(target, { id, road: road.id });
      queue.push({ id: target, seconds: arrival, estimate: arrival + estimate(target) });
    }
  }
  return null;
}
