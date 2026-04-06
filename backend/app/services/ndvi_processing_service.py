from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import rasterio


@dataclass
class NdviStats:
    mean: float
    std: float
    histogram: list[float]


def compute_ndvi_from_raster(raster_path: str, red_band_index: int = 3, nir_band_index: int = 4) -> tuple[np.ndarray, NdviStats]:
    with rasterio.open(raster_path) as dataset:
        red = dataset.read(red_band_index).astype(np.float32)
        nir = dataset.read(nir_band_index).astype(np.float32)

        nodata = dataset.nodata
        if nodata is not None:
            red = np.where(red == nodata, np.nan, red)
            nir = np.where(nir == nodata, np.nan, nir)

    denominator = nir + red
    ndvi = np.where(np.abs(denominator) > 1e-6, (nir - red) / denominator, np.nan)
    ndvi = np.clip(ndvi, -1.0, 1.0)

    valid = ndvi[np.isfinite(ndvi)]
    if valid.size == 0:
        stats = NdviStats(mean=0.0, std=0.0, histogram=[0.0] * 5)
        return ndvi, stats

    histogram, _ = np.histogram(valid, bins=5, range=(-1.0, 1.0), density=True)
    stats = NdviStats(
        mean=round(float(np.mean(valid)), 6),
        std=round(float(np.std(valid)), 6),
        histogram=[round(float(x), 6) for x in histogram.tolist()],
    )
    return ndvi, stats

