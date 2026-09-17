import math
import numpy as np
from abc import ABC, abstractmethod
from datetime import date, timedelta
from typing import List, Tuple, Dict, Any
from app.schemas.demand import (
    DemandStatsSchema,
    ForecastPointSchema,
    ProductForecastResponseSchema,
)


class BaseForecaster(ABC):
    """Abstract interface for all demand forecasting models."""

    @abstractmethod
    def fit_predict(
        self,
        historical_series: List[Tuple[date, int]],
        horizon_days: int = 30,
        surge_multiplier: float = 1.0,
    ) -> List[ForecastPointSchema]:
        pass


class HoltLinearForecaster(BaseForecaster):
    r"""
    Holt's Linear Trend Exponential Smoothing.
    Level:   L_t = alpha * Y_t + (1 - alpha) * (L_{t-1} + b_{t-1})
    Trend:   b_t = beta * (L_t - L_{t-1}) + (1 - beta) * b_{t-1}
    Forecast: \hat{Y}_{t+h} = (L_t + h * b_t) * surge_multiplier
    """

    def __init__(self, alpha: float = 0.35, beta: float = 0.15):
        self.alpha = alpha
        self.beta = beta
        self.model_version = "HoltLinear-DoubleExponentialSmoothing-v1.0"

    def calculate_demand_stats(
        self, sku: str, name: str, historical_series: List[Tuple[date, int]]
    ) -> DemandStatsSchema:
        if not historical_series:
            return DemandStatsSchema(
                product_sku=sku,
                product_name=name,
                historical_days_analyzed=0,
                total_volume_demanded=0,
                daily_average_demand=0.0,
                daily_demand_std_dev=0.0,
                coefficient_of_variation=0.0,
                demand_pattern="UNKNOWN",
            )

        quantities = [q for _, q in historical_series]
        mean_d = float(np.mean(quantities))
        std_d = float(np.std(quantities)) if len(quantities) > 1 else 0.0
        cv = round(std_d / max(0.01, mean_d), 2)

        if cv < 0.30:
            pattern = "SMOOTH"
        elif cv < 0.65:
            pattern = "ERRATIC"
        else:
            pattern = "LUMPY"

        return DemandStatsSchema(
            product_sku=sku,
            product_name=name,
            historical_days_analyzed=len(historical_series),
            total_volume_demanded=int(sum(quantities)),
            daily_average_demand=round(mean_d, 2),
            daily_demand_std_dev=round(std_d, 2),
            coefficient_of_variation=cv,
            demand_pattern=pattern,
        )

    def fit_predict(
        self,
        historical_series: List[Tuple[date, int]],
        horizon_days: int = 30,
        surge_multiplier: float = 1.0,
    ) -> List[ForecastPointSchema]:
        if not historical_series:
            return []

        # Sort chronologically
        sorted_series = sorted(historical_series, key=lambda x: x[0])
        values = [float(q) for _, q in sorted_series]
        last_date = sorted_series[-1][0]

        # Initialization
        level = values[0]
        trend = (values[-1] - values[0]) / max(1, len(values) - 1)
        errors = []

        # Fitting loop
        for y in values:
            prev_level = level
            prev_trend = trend
            pred = prev_level + prev_trend
            errors.append(y - pred)

            level = self.alpha * y + (1.0 - self.alpha) * (prev_level + prev_trend)
            trend = self.beta * (level - prev_level) + (1.0 - self.beta) * prev_trend

        # Residual standard error for confidence interval
        residuals_std = float(np.std(errors)) if len(errors) > 2 else 5.0

        # Generate future horizon predictions
        forecasts = []
        for h in range(1, horizon_days + 1):
            future_date = last_date + timedelta(days=h)
            point_pred = max(0.0, (level + (h * trend)) * surge_multiplier)
            
            # 95% confidence bounds (z = 1.96 * std * sqrt(h))
            margin = 1.96 * residuals_std * math.sqrt(1.0 + (h * 0.05))
            lower_bound = max(0.0, point_pred - margin)
            upper_bound = point_pred + margin

            forecasts.append(
                ForecastPointSchema(
                    forecast_date=future_date,
                    forecasted_quantity=round(point_pred, 1),
                    confidence_lower_bound=round(lower_bound, 1),
                    confidence_upper_bound=round(upper_bound, 1),
                )
            )

        return forecasts


default_forecaster = HoltLinearForecaster()
