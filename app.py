import streamlit as st

st.set_page_config(page_title="DW&V Coursework", layout="wide")

st.title("DW&V Coursework — Data Cleaning & Visual Studio")
st.write("Use the pages on the left to upload data, clean it, visualize it, and export.")

# Session State
if "df_raw" not in st.session_state:
    st.session_state.df_raw = None
if "df" not in st.session_state:
    st.session_state.df = None
if "log" not in st.session_state:
    st.session_state.log = []