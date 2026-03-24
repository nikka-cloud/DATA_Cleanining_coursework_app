import pandas as pd
import matplotlib.pyplot as plt


def ensure_datetime(df: pd.DataFrame, date_col: str) -> pd.DataFrame:
    """Ensure date column is datetime (coerce invalid to NaT)."""
    out = df.copy()
    out[date_col] = pd.to_datetime(out[date_col], errors="coerce", infer_datetime_format=True)
    return out


def add_total_sales(df: pd.DataFrame, sales_cols: list[str], total_col: str = "total_sales") -> pd.DataFrame:
    """Add a total sales column as row-wise sum of chosen numeric columns."""
    out = df.copy()
    existing = [c for c in sales_cols if c in out.columns]
    out[total_col] = out[existing].sum(axis=1, numeric_only=True)
    return out


def line_chart(df: pd.DataFrame, x: str, y: str, title: str):
    """Return a matplotlib figure for a line chart."""
    fig, ax = plt.subplots()
    ax.plot(df[x], df[y])
    ax.set_title(title)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    fig.autofmt_xdate()
    return fig


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str):
    """Return a matplotlib figure for a bar chart."""
    fig, ax = plt.subplots()
    ax.bar(df[x].astype(str), df[y])
    ax.set_title(title)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.tick_params(axis="x", labelrotation=45)
    return fig


def hist_chart(df: pd.DataFrame, col: str, bins: int, title: str):
    """Return a matplotlib figure for a histogram."""
    fig, ax = plt.subplots()
    ax.hist(df[col].dropna(), bins=bins)
    ax.set_title(title)
    ax.set_xlabel(col)
    ax.set_ylabel("Count")
    return fig


def scatter_chart(df: pd.DataFrame, x: str, y: str, title: str):
    """Return a matplotlib figure for a scatter plot."""
    fig, ax = plt.subplots()
    ax.scatter(df[x], df[y])
    ax.set_title(title)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    return fig