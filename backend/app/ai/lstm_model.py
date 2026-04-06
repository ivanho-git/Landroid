from __future__ import annotations

from dataclasses import dataclass

import numpy as np

try:
    import torch
    from torch import nn
except Exception:  # pragma: no cover
    torch = None
    nn = None


@dataclass
class ForecastResult:
    future_ndvi: list[float]
    trend: str
    health_classification: str


if nn is not None:
    class NdviLSTM(nn.Module):
        def __init__(self, input_size: int = 3, hidden_size: int = 32, num_layers: int = 2) -> None:
            super().__init__()
            self.lstm = nn.LSTM(input_size=input_size, hidden_size=hidden_size, num_layers=num_layers, batch_first=True)
            self.fc = nn.Linear(hidden_size, 1)

        def forward(self, x):
            out, _ = self.lstm(x)
            out = out[:, -1, :]
            return self.fc(out)
else:
    class NdviLSTM:  # type: ignore[no-redef]
        def __init__(self, *args, **kwargs) -> None:
            raise RuntimeError("PyTorch is required for LSTM inference")


def _build_sequences(features: np.ndarray, target: np.ndarray, window: int) -> tuple[np.ndarray, np.ndarray]:
    xs, ys = [], []
    for i in range(window, len(features)):
        xs.append(features[i - window : i])
        ys.append(target[i])
    return np.array(xs, dtype=np.float32), np.array(ys, dtype=np.float32)


def _minmax_scale(values: np.ndarray) -> tuple[np.ndarray, float, float]:
    min_v = float(np.min(values))
    max_v = float(np.max(values))
    if max_v - min_v < 1e-9:
        return np.zeros_like(values), min_v, max_v
    return (values - min_v) / (max_v - min_v), min_v, max_v


def _inverse_minmax(value: float, min_v: float, max_v: float) -> float:
    return value * (max_v - min_v) + min_v


def forecast_ndvi_lstm(
    ndvi_series: list[float],
    rainfall_series: list[float],
    temperature_series: list[float],
    horizon_days: int = 30,
    window_size: int = 14,
) -> ForecastResult:
    if torch is None or nn is None:
        raise RuntimeError("PyTorch is required for LSTM inference")

    n = min(len(ndvi_series), len(rainfall_series), len(temperature_series))
    if n < window_size + 3:
        raise ValueError("Not enough time-series points for LSTM training")

    ndvi = np.array(ndvi_series[-n:], dtype=np.float32)
    rain = np.array(rainfall_series[-n:], dtype=np.float32)
    temp = np.array(temperature_series[-n:], dtype=np.float32)

    ndvi_scaled, ndvi_min, ndvi_max = _minmax_scale(ndvi)
    rain_scaled, _, _ = _minmax_scale(rain)
    temp_scaled, _, _ = _minmax_scale(temp)

    features = np.stack([ndvi_scaled, rain_scaled, temp_scaled], axis=1)
    xs, ys = _build_sequences(features, ndvi_scaled, window_size)

    x_tensor = torch.tensor(xs, dtype=torch.float32)
    y_tensor = torch.tensor(ys, dtype=torch.float32).unsqueeze(1)

    model = NdviLSTM(input_size=3)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.MSELoss()

    model.train()
    for _ in range(120):
        optimizer.zero_grad()
        preds = model(x_tensor)
        loss = loss_fn(preds, y_tensor)
        loss.backward()
        optimizer.step()

    model.eval()
    future_scaled: list[float] = []
    seq = features[-window_size:].copy()
    with torch.no_grad():
        for _ in range(horizon_days):
            pred = model(torch.tensor(seq[np.newaxis, :, :], dtype=torch.float32)).item()
            pred = max(0.0, min(1.0, pred))
            future_scaled.append(pred)
            seq = np.vstack([seq[1:], np.array([pred, seq[-1, 1], seq[-1, 2]], dtype=np.float32)])

    future = [round(_inverse_minmax(v, ndvi_min, ndvi_max), 4) for v in future_scaled]
    avg_future = float(np.mean(future))
    trend = "improving" if future[-1] >= ndvi[-1] else "declining"

    if avg_future >= 0.65:
        classification = "healthy"
    elif avg_future >= 0.4:
        classification = "moderate"
    else:
        classification = "stressed"

    return ForecastResult(future_ndvi=future, trend=trend, health_classification=classification)

