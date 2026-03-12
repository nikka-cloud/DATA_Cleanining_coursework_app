import streamlit as st
import pandas as pd

st.title("Upload & Overview")

uploaded = st.file_uploader("Upload a CSV", type=["csv"])
if uploaded is not None:
    df = pd.read_csv(uploaded)
    st.session_state.df_raw = df.copy()
    st.session_state.df = df.copy()
    st.success(f"Loaded {df.shape[0]} rows × {df.shape[1]} cols")
    st.dataframe(df.head(30), use_container_width=True)
else:
    st.info("Upload a CSV to start.")