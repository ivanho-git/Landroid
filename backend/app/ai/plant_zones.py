from typing import BinaryIO

import numpy as np


def classify_ndvi_array(values: np.ndarray) -> dict[str, float]:
    valid = values[np.isfinite(values)]
    if valid.size == 0:
        return {"stressed": 0.0, "sparse": 0.0, "healthy": 0.0, "dense": 0.0}

    total = float(valid.size)
    stressed = float(np.sum(valid < 0.2))
    sparse = float(np.sum((valid >= 0.2) & (valid < 0.4)))
    healthy = float(np.sum((valid >= 0.4) & (valid <= 0.6)))
    dense = float(np.sum(valid > 0.6))

    return {
        "stressed": round((stressed / total) * 100.0, 2),
        "sparse": round((sparse / total) * 100.0, 2),
        "healthy": round((healthy / total) * 100.0, 2),
        "dense": round((dense / total) * 100.0, 2),
    }


def read_ndvi_tiff_bytes(raw_bytes: bytes) -> np.ndarray:
    from rasterio.io import MemoryFile

    with MemoryFile(raw_bytes) as mem_file:
        with mem_file.open() as dataset:
            first_band = dataset.read(1)
            return first_band.astype(np.float32)


def read_ndvi_tiff_file(file_obj: BinaryIO) -> np.ndarray:
    import rasterio

    with rasterio.open(file_obj) as dataset:
        return dataset.read(1).astype(np.float32)

