import streamlit as st
import pandas as pd

from core.transforms import (
    make_entry,
    drop_duplicates,
    drop_missing,
    fill_missing,
    convert_type,
    rename_column,
    drop_columns,
    replay,
)

st.title("Cleaning Studio")

# Pull the current working data + original raw data from session
df_raw = st.session_state.get("df_raw")
df = st.session_state.get("df")
log = st.session_state.get("log", [])

if df is None:
    st.info("Upload a dataset first (Upload & Overview page).")
    st.stop()

# ---------------------------------------------------------
# Global controls: Undo and Reset
# Undo works by removing last step and replaying remaining steps from df_raw
# ---------------------------------------------------------
c1, c2, _ = st.columns([1, 1, 2])

with c1:
    if st.button("Undo last", disabled=len(log) == 0):
        log.pop()
        st.session_state.log = log
        st.session_state.df = replay(df_raw, log)
        st.success("Undid last step.")

with c2:
    if st.button("Reset all"):
        st.session_state.log = []
        st.session_state.df = df_raw.copy()
        st.success("Reset to original dataset.")

st.caption("Tip: Every action is logged. Undo works by replaying steps from the original data.")

# Two-panel layout: controls (left) + preview/log (right)
left, right = st.columns([1, 1.2])

with left:
    tabs = st.tabs(["Missing", "Duplicates", "Types", "Columns"])

    # =========================
    # Missing values
    # =========================
    with tabs[0]:
        st.subheader("Missing values")

        # Use a form so changes apply only when user clicks Submit (better UX)
        with st.form("missing_form"):
            cols = st.multiselect("Columns to fill (optional)", options=list(df.columns))
            method = st.selectbox("Fill method", ["mode", "mean", "median", "constant", "ffill", "bfill"])

            constant = None
            if method == "constant":
                constant = st.text_input("Constant value", "")

            do_drop = st.checkbox("Also drop rows/cols by missing threshold?")

            axis = "rows"
            threshold = 50.0
            if do_drop:
                axis = st.selectbox("Drop on", ["rows", "cols"])
                threshold = st.slider("Drop items with > X% missing", 1.0, 100.0, 50.0, 1.0)

            submitted = st.form_submit_button("Apply missing handling")

        if submitted:
            before = st.session_state.df
            after = before

            # 1) Fill missing (if columns selected)
            if cols:
                after = fill_missing(after, cols=cols, method=method, constant=constant)

                step = {"action": "fill_missing", "params": {"cols": cols, "method": method, "constant": constant}}
                st.session_state.log.append(step)
                st.session_state.log[-1].update(make_entry("fill_missing", step["params"], before, after))

            # 2) Drop by threshold (optional)
            if do_drop:
                before2 = after
                after = drop_missing(after, axis=axis, threshold_pct=threshold)

                step = {"action": "drop_missing", "params": {"axis": axis, "threshold_pct": threshold}}
                st.session_state.log.append(step)
                st.session_state.log[-1].update(make_entry("drop_missing", step["params"], before2, after))

            st.session_state.df = after
            st.success("Missing handling applied.")
            st.rerun()

    # =========================
    # Duplicates
    # =========================
    with tabs[1]:
        st.subheader("Duplicates")

        with st.form("dupe_form"):
            subset = st.multiselect("Subset columns (empty = full row)", options=list(df.columns))
            keep = st.selectbox("Keep", ["first", "last", False])
            submitted = st.form_submit_button("Remove duplicates")

        if submitted:
            before = st.session_state.df
            after = drop_duplicates(before, subset=subset if subset else None, keep=keep)

            step = {"action": "drop_duplicates", "params": {"subset": subset if subset else None, "keep": keep}}
            st.session_state.log.append(step)
            st.session_state.log[-1].update(make_entry("drop_duplicates", step["params"], before, after))

            st.session_state.df = after
            st.success("Duplicates removed.")
            st.rerun()

    # =========================
    # Type conversion
    # =========================
    with tabs[2]:
        st.subheader("Type conversion")

        with st.form("type_form"):
            col = st.selectbox("Column", options=list(df.columns))
            target = st.selectbox("Convert to", ["numeric", "datetime", "string", "category"])
            submitted = st.form_submit_button("Convert")

        if submitted:
            before = st.session_state.df
            after = convert_type(before, col=col, target=target)

            step = {"action": "convert_type", "params": {"col": col, "target": target}}
            st.session_state.log.append(step)
            st.session_state.log[-1].update(make_entry("convert_type", step["params"], before, after))

            st.session_state.df = after
            st.success("Type conversion applied.")
            st.rerun()

    # =========================
    # Rename / Drop columns
    # =========================
    with tabs[3]:
        st.subheader("Rename / Drop columns")

        with st.form("rename_form"):
            old = st.selectbox("Rename column", options=["(none)"] + list(df.columns))
            new = st.text_input("New name")
            submitted_rename = st.form_submit_button("Rename")

        if submitted_rename and old != "(none)" and new:
            before = st.session_state.df
            after = rename_column(before, old=old, new=new)

            step = {"action": "rename_column", "params": {"old": old, "new": new}}
            st.session_state.log.append(step)
            st.session_state.log[-1].update(make_entry("rename_column", step["params"], before, after))

            st.session_state.df = after
            st.success("Column renamed.")
            st.rerun()

        with st.form("dropcols_form"):
            cols = st.multiselect("Drop columns", options=list(df.columns))
            submitted_drop = st.form_submit_button("Drop selected columns")

        if submitted_drop and cols:
            before = st.session_state.df
            after = drop_columns(before, cols=cols)

            step = {"action": "drop_columns", "params": {"cols": cols}}
            st.session_state.log.append(step)
            st.session_state.log[-1].update(make_entry("drop_columns", step["params"], before, after))

            st.session_state.df = after
            st.success("Columns dropped.")
            st.rerun()

with right:
    st.subheader("Preview")
    st.write(f"Current shape: **{st.session_state.df.shape[0]} rows × {st.session_state.df.shape[1]} cols**")
    st.dataframe(st.session_state.df.head(50), use_container_width=True)

    st.subheader("Transformation log")
    if st.session_state.log:
        st.dataframe(pd.DataFrame(st.session_state.log), use_container_width=True)
    else:
        st.info("No transformations applied yet.")