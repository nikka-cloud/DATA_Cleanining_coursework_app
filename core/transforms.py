from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd


def _now() -> str:
    """Return a consistent timestamp string for logs."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class LogEntry:
    """
    Minimal “transformation log” record.

    Why it matters:
    - Helps grading: shows reproducible workflow
    - Enables Undo via replay from df_raw
    """
    time: str
    action: str
    params: Dict[str, Any]
    rows_before: int
    rows_after: int
    cols_before: int
    cols_after: int


def make_entry(action: str, params: Dict[str, Any], before: pd.DataFrame, after: pd.DataFrame) -> Dict[str, Any]:
    """Create a serializable log entry from before/after DataFrames."""
    e = LogEntry(
        time=_now(),
        action=action,
        params=params,
        rows_before=int(before.shape[0]),
        rows_after=int(after.shape[0]),
        cols_before=int(before.shape[1]),
        cols_after=int(after.shape[1]),
    )
    return asdict(e)


# =========================================================
# TRANSFORM OPERATIONS (pure functions)
# Each function returns a new DataFrame and does NOT touch session_state.
# =========================================================

def drop_duplicates(df: pd.DataFrame, subset: Optional[List[str]] = None, keep: str = "first") -> pd.DataFrame:
    """
    Remove duplicate rows.

    subset=None => consider full row.
    keep: "first" | "last" | False (drop all duplicates).
    """
    return df.drop_duplicates(subset=subset if subset else None, keep=keep)


def drop_missing(df: pd.DataFrame, axis: str = "rows", threshold_pct: float = 100.0) -> pd.DataFrame:
    """
    Drop rows/columns based on missing-value percentage.

    axis: "rows" or "cols"
    threshold_pct: drop items with > threshold_pct missing.

    Example:
      threshold_pct=50 means drop rows/cols where more than 50% are missing.
    """
    if df.empty:
        return df

    threshold_pct = max(0.0, min(100.0, float(threshold_pct)))

    if axis == "rows":
        # Minimum non-null values required to keep a row
        min_non_null = int((100.0 - threshold_pct) / 100.0 * df.shape[1])
        min_non_null = max(1, min(df.shape[1], min_non_null))
        return df.dropna(axis=0, thresh=min_non_null)

    # axis == "cols"
    min_non_null = int((100.0 - threshold_pct) / 100.0 * df.shape[0])
    min_non_null = max(1, min(df.shape[0], min_non_null))
    return df.dropna(axis=1, thresh=min_non_null)


def fill_missing(df: pd.DataFrame, cols: List[str], method: str, constant: Any = None) -> pd.DataFrame:
    """
    Fill missing values in selected columns.

    Supported methods:
      - mean / median (numeric only)
      - mode (works for most)
      - constant (user-provided)
      - ffill / bfill (time/order-based fill)
    """
    out = df.copy()
    if not cols:
        return out

    if method == "constant":
        out[cols] = out[cols].fillna(constant)
        return out

    if method in {"ffill", "bfill"}:
        out[cols] = out[cols].fillna(method=method)
        return out

    # Column-by-column handling (safer for mixed dtypes)
    for c in cols:
        if c not in out.columns:
            continue

        s = out[c]

        if method == "mean" and pd.api.types.is_numeric_dtype(s):
            out[c] = s.fillna(s.mean())

        elif method == "median" and pd.api.types.is_numeric_dtype(s):
            out[c] = s.fillna(s.median())

        elif method == "mode":
            m = s.mode(dropna=True)
            if len(m) > 0:
                out[c] = s.fillna(m.iloc[0])

    return out


def convert_type(df: pd.DataFrame, col: str, target: str) -> pd.DataFrame:
    """
    Convert a column to a chosen type.

    Note:
    - numeric/datetime use coercion, so invalid values become NaN/NaT
    """
    out = df.copy()
    if col not in out.columns:
        return out

    if target == "numeric":
        out[col] = pd.to_numeric(out[col], errors="coerce")

    elif target == "datetime":
        out[col] = pd.to_datetime(out[col], errors="coerce", infer_datetime_format=True)

    elif target == "string":
        out[col] = out[col].astype("string")

    elif target == "category":
        out[col] = out[col].astype("category")

    return out


def rename_column(df: pd.DataFrame, old: str, new: str) -> pd.DataFrame:
    """Rename a single column (no-op if names invalid)."""
    out = df.copy()
    if old in out.columns and new:
        out = out.rename(columns={old: new})
    return out


def drop_columns(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    """Drop selected columns (ignores any that do not exist)."""
    out = df.copy()
    cols = [c for c in cols if c in out.columns]
    if cols:
        out = out.drop(columns=cols)
    return out


# =========================================================
# REPLAY (used for Undo)
# Strategy:
# - keep df_raw unchanged
# - store a list of steps
# - rebuild df by applying steps in order
# =========================================================

def apply_step(df: pd.DataFrame, step: Dict[str, Any]) -> pd.DataFrame:
    """Apply one logged step to a DataFrame."""
    action = step.get("action")
    params = step.get("params", {})

    if action == "drop_duplicates":
        return drop_duplicates(df, subset=params.get("subset"), keep=params.get("keep", "first"))

    if action == "drop_missing":
        return drop_missing(df, axis=params.get("axis", "rows"), threshold_pct=params.get("threshold_pct", 100.0))

    if action == "fill_missing":
        return fill_missing(df, cols=params.get("cols", []), method=params.get("method", "mode"), constant=params.get("constant"))

    if action == "convert_type":
        return convert_type(df, col=params.get("col"), target=params.get("target"))

    if action == "rename_column":
        return rename_column(df, old=params.get("old"), new=params.get("new"))

    if action == "drop_columns":
        return drop_columns(df, cols=params.get("cols", []))

    # Unknown step => no-op (safe default)
    return df


def replay(df_raw: pd.DataFrame, log: List[Dict[str, Any]]) -> pd.DataFrame:
    """Rebuild df from df_raw by replaying all steps."""
    df = df_raw.copy()
    for step in log:
        df = apply_step(df, step)
    return df