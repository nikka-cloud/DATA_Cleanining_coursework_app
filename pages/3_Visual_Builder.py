# pages/3_Visual_Builder.py
# Streamlit Visual Builder (Coursework requirement: >= 6 chart types using matplotlib)

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


# -----------------------------
# Helpers (kept local for simplicity)
# -----------------------------
def _is_numeric(s: pd.Series) -> bool:
    return pd.api.types.is_numeric_dtype(s)


def _is_datetime(s: pd.Series) -> bool:
    return pd.api.types.is_datetime64_any_dtype(s)


def _coerce_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Best-effort numeric coercion (keeps non-convertible as NaN)."""
    out = df.copy()
    for c in cols:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


def _apply_filters(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """
    Sidebar filters:
      - categorical filter (multi-select)
      - numeric range filter (min/max)
    Returns filtered df + a small list of filter-metadata (for optional logging/reporting).
    """
    meta = []
    if df.empty:
        return df, meta

    with st.sidebar:
        st.subheader("Filters")
        st.caption("Optional: filter dataset before plotting.")

        # Categorical filters
        cat_cols = [c for c in df.columns if df[c].dtype == "object" or str(df[c].dtype) == "category"]
        if cat_cols:
            cat_pick = st.selectbox("Categorical column", ["(none)"] + cat_cols, index=0)
            if cat_pick != "(none)":
                vals = df[cat_pick].dropna().astype(str).unique().tolist()
                vals = sorted(vals)[:5000]  # safety for huge categories
                chosen = st.multiselect("Keep values", options=vals)
                if chosen:
                    df = df[df[cat_pick].astype(str).isin(chosen)]
                    meta.append({"filter": "categorical", "col": cat_pick, "values": chosen})

        # Numeric range filters
        num_cols = [c for c in df.columns if _is_numeric(df[c])]
        if num_cols:
            num_pick = st.selectbox("Numeric column", ["(none)"] + num_cols, index=0)
            if num_pick != "(none)":
                s = df[num_pick].dropna()
                if not s.empty:
                    lo, hi = float(s.min()), float(s.max())
                    sel = st.slider("Range", min_value=lo, max_value=hi, value=(lo, hi))
                    df = df[(df[num_pick] >= sel[0]) & (df[num_pick] <= sel[1])]
                    meta.append({"filter": "numeric_range", "col": num_pick, "range": [sel[0], sel[1]]})

        st.divider()
        st.caption("Tip: Filters apply to ALL charts below.")

    return df, meta


def _corr_heatmap(df_num: pd.DataFrame, title: str = "Correlation Heatmap"):
    """Matplotlib correlation heatmap."""
    corr = df_num.corr(numeric_only=True)
    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(corr.values)
    ax.set_title(title)
    ax.set_xticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=90, fontsize=8)
    ax.set_yticks(range(len(corr.columns)))
    ax.set_yticklabels(corr.columns, fontsize=8)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.grid(False)
    return fig


# -----------------------------
# Page
# -----------------------------
st.title("Visual Builder")
st.caption("Build charts from your cleaned dataset (matplotlib).")

df = st.session_state.get("df")
df_raw = st.session_state.get("df_raw")
log = st.session_state.get("log", [])

if df is None or df_raw is None:
    st.info("Upload a dataset first in **Upload & Overview**.")
    st.stop()

# Work on a copy so we never mutate session df accidentally
work = df.copy()

# Try to auto-detect a datetime column (nice UX)
datetime_candidates = [c for c in work.columns if _is_datetime(work[c])]
if not datetime_candidates:
    # common names
    for c in work.columns:
        if c.lower() in {"date", "datum", "datetime", "timestamp"}:
            datetime_candidates.append(c)

# Apply sidebar filters (optional)
work, filter_meta = _apply_filters(work)

st.write(f"Filtered shape: **{work.shape[0]} rows × {work.shape[1]} cols**")

# Column picks
num_cols = [c for c in work.columns if _is_numeric(work[c])]
cat_cols = [c for c in work.columns if (work[c].dtype == "object" or str(work[c].dtype) == "category")]
dt_cols = [c for c in work.columns if _is_datetime(work[c])]

# If user has "date" stored as object, offer convert suggestion
maybe_date = [c for c in work.columns if c.lower() in {"date", "datum"} and not _is_datetime(work[c])]
if maybe_date:
    st.warning(
        f"Column **{maybe_date[0]}** looks like a date but isn’t datetime yet. "
        "Convert it in **Cleaning Studio → Types → datetime** for best time-series charts."
    )

chart_type = st.selectbox(
    "Chart type",
    [
        "Histogram",
        "Box Plot",
        "Scatter Plot",
        "Line Chart",
        "Bar Chart (aggregate)",
        "Correlation Heatmap",
    ],
)

st.divider()

# Common UI controls
with st.expander("Chart options", expanded=True):
    st.caption("Pick columns + settings. The app will block invalid combos instead of crashing.")

    if chart_type == "Histogram":
        if not num_cols:
            st.error("No numeric columns available for histogram.")
            st.stop()
        col = st.selectbox("Numeric column", num_cols)
        bins = st.slider("Bins", 5, 100, 30)
        show_density = st.checkbox("Show density curve (simple)", value=False)

    elif chart_type == "Box Plot":
        if not num_cols:
            st.error("No numeric columns available for box plot.")
            st.stop()
        y = st.selectbox("Numeric column (Y)", num_cols)
        group = st.selectbox("Group by (optional)", ["(none)"] + cat_cols, index=0)

    elif chart_type == "Scatter Plot":
        if len(num_cols) < 2:
            st.error("Need at least 2 numeric columns for scatter plot.")
            st.stop()
        x = st.selectbox("X (numeric)", num_cols, index=0)
        y = st.selectbox("Y (numeric)", num_cols, index=1)
        color_by = st.selectbox("Color by (optional category)", ["(none)"] + cat_cols, index=0)

    elif chart_type == "Line Chart":
        # prefer datetime on x, but allow numeric x if no datetime exists
        x_candidates = dt_cols + num_cols
        if not x_candidates or not num_cols:
            st.error("Line chart needs an X (datetime or numeric) and at least one numeric Y column.")
            st.stop()

        x = st.selectbox("X axis (datetime recommended)", x_candidates, index=0)
        y = st.selectbox("Y axis (numeric)", num_cols, index=0)
        group = st.selectbox("Group by (optional category)", ["(none)"] + cat_cols, index=0)

        # aggregation for time series if duplicates exist per date
        agg = st.selectbox("Aggregation (if multiple rows per X)", ["sum", "mean", "median", "count"], index=0)

    elif chart_type == "Bar Chart (aggregate)":
        if not cat_cols or not num_cols:
            st.error("Bar chart needs at least 1 categorical column and 1 numeric column.")
            st.stop()

        x = st.selectbox("Category (X)", cat_cols)
        y = st.selectbox("Numeric (Y)", num_cols)
        agg = st.selectbox("Aggregate", ["sum", "mean", "median", "count"], index=0)
        top_n = st.slider("Top N categories", 3, 30, 10)

    elif chart_type == "Correlation Heatmap":
        if len(num_cols) < 2:
            st.error("Need at least 2 numeric columns for correlation heatmap.")
            st.stop()
        chosen = st.multiselect("Numeric columns", options=num_cols, default=num_cols[:8])
        if len(chosen) < 2:
            st.warning("Select at least 2 numeric columns.")
            st.stop()

st.divider()

# Generate chart
if st.button("Generate chart", type="primary"):
    fig = None

    try:
        # HISTOGRAM
        if chart_type == "Histogram":
            s = work[col].dropna()
            fig, ax = plt.subplots(figsize=(9, 4))
            ax.hist(s, bins=bins)
            ax.set_title(f"Histogram: {col}")
            ax.set_xlabel(col)
            ax.set_ylabel("Count")

            if show_density and len(s) > 5:
                # simple density using numpy histogram normalization
                counts, edges = np.histogram(s, bins=bins, density=True)
                centers = (edges[:-1] + edges[1:]) / 2
                ax2 = ax.twinx()
                ax2.plot(centers, counts)
                ax2.set_ylabel("Density")

        # BOX PLOT
        elif chart_type == "Box Plot":
            fig, ax = plt.subplots(figsize=(9, 4))
            if group == "(none)":
                ax.boxplot(work[y].dropna(), vert=True)
                ax.set_title(f"Box plot: {y}")
                ax.set_xticks([1])
                ax.set_xticklabels([y])
            else:
                # group boxplots
                tmp = work[[group, y]].dropna()
                # safety: limit groups
                groups = tmp[group].astype(str).unique().tolist()[:20]
                data = [tmp[tmp[group].astype(str) == g][y].values for g in groups]
                ax.boxplot(data, vert=True, labels=groups)
                ax.set_title(f"Box plot: {y} grouped by {group} (top 20 groups)")
                ax.tick_params(axis="x", rotation=45)

        # SCATTER
        elif chart_type == "Scatter Plot":
            fig, ax = plt.subplots(figsize=(9, 5))
            tmp = work[[x, y] + ([] if color_by == "(none)" else [color_by])].dropna()
            if color_by == "(none)":
                ax.scatter(tmp[x], tmp[y])
            else:
                # simple category color split (limit groups)
                cats = tmp[color_by].astype(str).unique().tolist()[:8]
                for c in cats:
                    d = tmp[tmp[color_by].astype(str) == c]
                    ax.scatter(d[x], d[y], label=c)
                ax.legend(title=color_by, fontsize=8)

            ax.set_title(f"Scatter: {y} vs {x}")
            ax.set_xlabel(x)
            ax.set_ylabel(y)

        # LINE
        elif chart_type == "Line Chart":
            cols = [x, y] + ([] if group == "(none)" else [group])
            tmp = work[cols].dropna()

            # Aggregate if needed
            if group == "(none)":
                g = tmp.groupby(x)[y]
                if agg == "sum":
                    tmp2 = g.sum().reset_index()
                elif agg == "mean":
                    tmp2 = g.mean().reset_index()
                elif agg == "median":
                    tmp2 = g.median().reset_index()
                else:
                    tmp2 = g.count().reset_index(name=y)
            else:
                g = tmp.groupby([x, group])[y]
                if agg == "sum":
                    tmp2 = g.sum().reset_index()
                elif agg == "mean":
                    tmp2 = g.mean().reset_index()
                elif agg == "median":
                    tmp2 = g.median().reset_index()
                else:
                    tmp2 = g.count().reset_index(name=y)

            # Sort for plotting
            tmp2 = tmp2.sort_values(by=x)

            fig, ax = plt.subplots(figsize=(10, 5))
            if group == "(none)":
                ax.plot(tmp2[x], tmp2[y])
            else:
                groups = tmp2[group].astype(str).unique().tolist()[:8]
                for gname in groups:
                    d = tmp2[tmp2[group].astype(str) == gname]
                    ax.plot(d[x], d[y], label=gname)
                ax.legend(title=group, fontsize=8)

            ax.set_title(f"Line: {y} by {x} ({agg})")
            ax.set_xlabel(x)
            ax.set_ylabel(y)
            if _is_datetime(tmp2[x]):
                fig.autofmt_xdate()

        # BAR (AGG)
        elif chart_type == "Bar Chart (aggregate)":
            tmp = work[[x, y]].dropna()

            if agg == "sum":
                tmp2 = tmp.groupby(x)[y].sum()
            elif agg == "mean":
                tmp2 = tmp.groupby(x)[y].mean()
            elif agg == "median":
                tmp2 = tmp.groupby(x)[y].median()
            else:
                tmp2 = tmp.groupby(x)[y].count()

            tmp2 = tmp2.sort_values(ascending=False).head(top_n)

            fig, ax = plt.subplots(figsize=(10, 5))
            ax.bar(tmp2.index.astype(str), tmp2.values)
            ax.set_title(f"Bar: {agg}({y}) by {x} (Top {top_n})")
            ax.set_xlabel(x)
            ax.set_ylabel(f"{agg}({y})" if agg != "count" else "count")
            ax.tick_params(axis="x", rotation=45)

        # CORR HEATMAP
        elif chart_type == "Correlation Heatmap":
            tmp = work[chosen].copy()
            tmp = _coerce_numeric(tmp, chosen).dropna()
            fig = _corr_heatmap(tmp, title="Correlation Heatmap (filtered)")

        # Render
        st.pyplot(fig, use_container_width=True)

        # Optional: log chart creation (nice for report quality)
        # (Doesn't change df, so rows/cols before/after stay the same)
        chart_step = {
            "action": "plot_chart",
            "params": {
                "chart_type": chart_type,
                "filters": filter_meta,
            },
            "time": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
            "rows_before": int(df.shape[0]),
            "rows_after": int(df.shape[0]),
            "cols_before": int(df.shape[1]),
            "cols_after": int(df.shape[1]),
        }
        st.session_state.log.append(chart_step)

    except Exception as e:
        st.error(f"Chart failed safely (no crash). Error: {e}")

else:
    st.info("Pick a chart type + options, then press **Generate chart**.")