"""The three RegionPacks: bounding boxes, gauges and source tiles (one place, no magic numbers elsewhere)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Region:
    id: str
    name: str
    bbox: tuple[float, float, float, float]  # west, south, east, north (EPSG:4326)
    station: str  # IMGW station name in the daily archive and live API
    dem_tiles: tuple[str, ...]  # Copernicus DEM GLO-30 tile stems
    has_historical_ems: bool
    gfm_tiles: tuple[str, ...] = ()  # Equi7 tiles of the 2024-09-15 GFM scenes
    fold: int | None = None  # cross-validation fold (None = zero-shot region)


DEM_N50_E017 = "Copernicus_DSM_COG_10_N50_00_E017_00_DEM"
DEM_N52_E021 = "Copernicus_DSM_COG_10_N52_00_E021_00_DEM"

REGIONS: dict[str, Region] = {
    "nysa-2024": Region(
        id="nysa-2024",
        name="Nysa 2024",
        bbox=(17.25, 50.42, 17.55, 50.58),
        station="NYSA",
        dem_tiles=(DEM_N50_E017,),
        has_historical_ems=True,
        gfm_tiles=("E051N018T3", "E054N018T3"),
        fold=1,
    ),
    "krapkowice-2024": Region(
        id="krapkowice-2024",
        name="Krapkowice 2024",
        bbox=(17.80, 50.33, 17.99, 50.50),
        station="KRAPKOWICE",
        dem_tiles=(DEM_N50_E017,),
        has_historical_ems=True,
        gfm_tiles=("E051N018T3", "E054N018T3"),
        fold=2,
    ),
    "warszawa-powisle": Region(
        id="warszawa-powisle",
        name="Warszawa Powiśle",
        bbox=(21.00, 52.19, 21.10, 52.27),
        station="WARSZAWA-BULWARY",
        dem_tiles=(DEM_N52_E021,),
        has_historical_ems=False,
    ),
}

# Sentinel-1 image behind EMSR756 AOI03 (both historical regions lie inside it).
IMAGE_TIME = "2024-09-15T05:01:00Z"
CELL_M = 30.0
