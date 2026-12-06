import { expect, test } from "vite-plus/test";
import { parseImgwReading, warsawTimeToUtcMs } from "./imgw";

test("converts Polish wall-clock time to UTC (CET in winter, CEST in summer)", () => {
  expect(warsawTimeToUtcMs("2026-12-05 21:50:00")).toBe(Date.UTC(2026, 11, 5, 20, 50));
  expect(warsawTimeToUtcMs("2024-09-15 07:01:00")).toBe(Date.UTC(2024, 8, 15, 5, 1));
  expect(warsawTimeToUtcMs("not a date")).toBeNull();
});

test("parses the IMGW hydro answer into stage and data age", () => {
  const row = {
    id_stacji: "150170060",
    stacja: "Nysa",
    stan_wody: "140",
    stan_wody_data_pomiaru: "2026-12-05 21:50:00",
  };
  const now = Date.UTC(2026, 11, 5, 22, 20);
  const r = parseImgwReading([{ ...row, id_stacji: "1" }, row], "150170060", now);
  expect(r).toEqual({
    stationId: "150170060",
    station: "Nysa",
    stageCm: 140,
    measured: "2026-12-05 21:50:00",
    ageH: 1.5,
  });
  expect(parseImgwReading(row, "150170060", now)?.stageCm).toBe(140);
  expect(parseImgwReading({ ...row, stan_wody: null }, "150170060", now)).toBeNull();
  expect(parseImgwReading([{ ...row, id_stacji: "999999999" }], "150170060", now)).toBeNull();
});
