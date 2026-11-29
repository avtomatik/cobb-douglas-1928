"""Historical specification and separately identified modern log-OLS fit."""

import numpy as np
import pandas as pd


def production(
    labor, capital, *, labor_exponent: float = 0.75, scale: float = 1.01
):
    """Constant returns: P = b L^k C^(1-k), with k the labor exponent."""
    if not np.isfinite([labor_exponent, scale]).all() or scale <= 0:
        raise ValueError("Invalid parameters")
    if np.any(np.asarray(labor) <= 0) or np.any(np.asarray(capital) <= 0):
        raise ValueError("Inputs must be positive")
    return (
        scale
        * np.power(labor, labor_exponent)
        * np.power(capital, 1 - labor_exponent)
    )


def fit_log_ols(data: pd.DataFrame) -> dict:
    """Descriptive fit of log(P/L) on log(C/L); not causal or historical LS."""
    l, c, p = (  # NOQA: E741
        data[col].to_numpy(dtype=float)
        for col in ("labor", "capital", "output")
    )
    if (
        len(l) < 3
        or not np.isfinite([l, c, p]).all()
        or np.any(np.array([l, c, p]) <= 0)
    ):
        raise ValueError(
            "At least three finite positive observations required"
        )
    x, y = np.log(c / l), np.log(p / l)
    design = np.column_stack([np.ones(len(x)), x])
    coef, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    if rank != 2:
        raise ValueError("Capital/labor ratio must vary")
    scale, capital_exponent = float(np.exp(coef[0])), float(coef[1])
    return {
        "method": "log_ols_constant_returns",
        "n": len(l),
        "scale": scale,
        "capital_exponent": capital_exponent,
        "labor_exponent": 1 - capital_exponent,
    }


def marginal_products(labor, capital, *, labor_exponent=0.75, scale=1.01):
    p = production(labor, capital, labor_exponent=labor_exponent, scale=scale)
    return labor_exponent * p / labor, (1 - labor_exponent) * p / capital
