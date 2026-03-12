import json
import streamlit as st

st.title("Export & Report")

df = st.session_state.get("df")
log = st.session_state.get("log", [])

if df is None:
    st.info("Upload a dataset first.")
    st.stop()

# ---------------------------------------
# Export cleaned dataset
# ---------------------------------------
st.subheader("Download cleaned dataset")

csv = df.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download CSV",
    data=csv,
    file_name="cleaned_data.csv",
    mime="text/csv",
)

# ---------------------------------------
# Export transformation report (reproducibility)
# ---------------------------------------
st.subheader("Download transformation report")

report = {
    "steps": log,
    "final_shape": {"rows": int(df.shape[0]), "cols": int(df.shape[1])},
}

st.download_button(
    "Download report (JSON)",
    data=json.dumps(report, indent=2),
    file_name="transformation_report.json",
    mime="application/json",
)

st.subheader("View report")
st.json(report)