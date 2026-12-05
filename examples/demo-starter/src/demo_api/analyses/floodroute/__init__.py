"""Flood-aware road passability spike (idea test, research only).

`geo` rasterises flood polygons and splits OSM ways into segments, `model` labels each segment
passable / risky / flooded for four methods and routes around closed ones, `fetch` downloads and
prepares the September 2024 Nysa AOI into the ignored `data/floodroute/` folder, and `backtest`
scores the methods against the Copernicus EMS observed flood extent.
"""
