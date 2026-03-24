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

if "processing" not in st.session_state:
    st.session_state.processing = False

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
    if st.button("Undo last", disabled=len(log) == 0 or st.session_state.processing):
        st.session_state.processing = True
        log.pop()
        st.session_state.log = log
        st.session_state.df = replay(df_raw, log)
        st.session_state.processing = False
        st.success("Undid last step.")
        st.rerun()

with c2:
    if st.button("Reset all", disabled=st.session_state.processing):
        st.session_state.processing = True
        st.session_state.log = []
        st.session_state.df = df_raw.copy()
        st.session_state.processing = False
        st.success("Reset to original dataset.")
        st.rerun()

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
            if st.session_state.processing:
                st.warning("⚠️ Already processing. Please wait.")
                st.stop()

            st.session_state.processing = True

            before = st.session_state.df.copy()
            after = before.copy()
            total_message = []

            # 1) Fill missing (if columns selected)
            if cols:
                after = fill_missing(after, cols=cols, method=method, constant=constant)

                step = {"action": "fill_missing", "params": {"cols": cols, "method": method, "constant": constant}}
                st.session_state.log.append(step)
                st.session_state.log[-1].update(make_entry("fill_missing", step["params"], before, after))

                total_message.append(f"Filled missing using {method}")

            # 2) Drop by threshold (optional)
            if do_drop:
                before2 = after.copy()
                after = drop_missing(after, axis=axis, threshold_pct=threshold)

                step = {"action": "drop_missing", "params": {"axis": axis, "threshold_pct": threshold}}
                st.session_state.log.append(step)
                st.session_state.log[-1].update(make_entry("drop_missing", step["params"], before2, after))

                total_message.append(f"Dropped by {threshold}% threshold on {axis}")

            st.session_state.df = after

            rows_before = len(before)
            rows_after = len(after)
            cols_before = before.shape[1]
            cols_after = after.shape[1]

            st.session_state.processing = False

            if not cols and not do_drop:
                st.info("No action selected.")
            elif rows_before == rows_after and cols_before == cols_after:
                st.warning(
                    f"⚠️ Action completed, but no data changed.\n\n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )
            else:
                st.success(
                    f"✅ {' + '.join(total_message)}\n\n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )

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
            if st.session_state.processing:
                st.warning("⚠️ Already processing. Please wait.")
                st.stop()

            st.session_state.processing = True

            before = st.session_state.df.copy()
            after = drop_duplicates(before, subset=subset if subset else None, keep=keep)

            step = {"action": "drop_duplicates", "params": {"subset": subset if subset else None, "keep": keep}}
            st.session_state.log.append(step)
            st.session_state.log[-1].update(make_entry("drop_duplicates", step["params"], before, after))

            st.session_state.df = after

            rows_before = len(before)
            rows_after = len(after)
            cols_before = before.shape[1]
            cols_after = after.shape[1]

            st.session_state.processing = False

            if rows_before == rows_after:
                st.warning(
                    f"⚠️ No duplicates found.\n\n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )
            else:
                st.success(
                    f"✅ Duplicates removed.\n\n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )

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
            if st.session_state.processing:
                st.warning("⚠️ Already processing. Please wait.")
                st.stop()

            st.session_state.processing = True

            before = st.session_state.df.copy()
            before_dtype = str(before[col].dtype)

            after = convert_type(before, col=col, target=target)

            step = {"action": "convert_type", "params": {"col": col, "target": target}}
            st.session_state.log.append(step)
            st.session_state.log[-1].update(make_entry("convert_type", step["params"], before, after))

            st.session_state.df = after

            after_dtype = str(after[col].dtype)
            rows_before = len(before)
            rows_after = len(after)
            cols_before = before.shape[1]
            cols_after = after.shape[1]

            st.session_state.processing = False

            if before_dtype == after_dtype:
                st.warning(
                    f"⚠️ Column type did not change for '{col}'.\n\n"
                    f"Type: {before_dtype} → {after_dtype}  \n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )
            else:
                st.success(
                    f"✅ Converted '{col}' to {target}.\n\n"
                    f"Type: {before_dtype} → {after_dtype}  \n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )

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
            if st.session_state.processing:
                st.warning("⚠️ Already processing. Please wait.")
                st.stop()

            st.session_state.processing = True

            before = st.session_state.df.copy()
            after = rename_column(before, old=old, new=new)

            step = {"action": "rename_column", "params": {"old": old, "new": new}}
            st.session_state.log.append(step)
            st.session_state.log[-1].update(make_entry("rename_column", step["params"], before, after))

            st.session_state.df = after

            rows_before = len(before)
            rows_after = len(after)
            cols_before = before.shape[1]
            cols_after = after.shape[1]

            st.session_state.processing = False

            if old == new or list(before.columns) == list(after.columns):
                st.warning(
                    f"⚠️ Column rename resulted in no visible change.\n\n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )
            else:
                st.success(
                    f"✅ Renamed column '{old}' → '{new}'.\n\n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )

            st.rerun()

        with st.form("dropcols_form"):
            cols = st.multiselect("Drop columns", options=list(df.columns))
            submitted_drop = st.form_submit_button("Drop selected columns")

        if submitted_drop:
            if st.session_state.processing:
                st.warning("⚠️ Already processing. Please wait.")
                st.stop()

            if not cols:
                st.info("No columns selected.")
                st.stop()

            st.session_state.processing = True

            before = st.session_state.df.copy()
            after = drop_columns(before, cols=cols)

            step = {"action": "drop_columns", "params": {"cols": cols}}
            st.session_state.log.append(step)
            st.session_state.log[-1].update(make_entry("drop_columns", step["params"], before, after))

            st.session_state.df = after

            rows_before = len(before)
            rows_after = len(after)
            cols_before = before.shape[1]
            cols_after = after.shape[1]

            st.session_state.processing = False

            if cols_before == cols_after:
                st.warning(
                    f"⚠️ No columns were dropped.\n\n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )
            else:
                st.success(
                    f"✅ Columns dropped: {', '.join(cols)}\n\n"
                    f"Rows: {rows_before} → {rows_after}  \n"
                    f"Columns: {cols_before} → {cols_after}"
                )

            st.rerun()

with right:
    st.subheader("Preview")
    st.write(f"Current shape: **{st.session_state.df.shape[0]} rows × {st.session_state.df.shape[1]} cols**")
    st.dataframe(st.session_state.df.head(50), width="stretch")

    st.subheader("Transformation log")
    if st.session_state.log:
        st.dataframe(pd.DataFrame(st.session_state.log), width="stretch")
    else:
        st.info("No transformations applied yet.")