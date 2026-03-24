import streamlit as st

st.set_page_config(page_title="DW&V Coursework", layout="wide")

st.title("DW&V Coursework — Data Cleaning & Visual Studio")
st.write("Use the pages on the left to upload data, clean it, visualize it, and export.")

# ----------------------------
# Session State
# ----------------------------
if "df_raw" not in st.session_state:
    st.session_state.df_raw = None

if "df" not in st.session_state:
    st.session_state.df = None

if "log" not in st.session_state:
    st.session_state.log = []

# Global UI feedback state
if "processing" not in st.session_state:
    st.session_state.processing = False

if "status_type" not in st.session_state:
    st.session_state.status_type = None   # "success", "error", "warning", "info"

if "status_msg" not in st.session_state:
    st.session_state.status_msg = ""

if "last_action" not in st.session_state:
    st.session_state.last_action = ""

if "trigger_action" not in st.session_state:
    st.session_state.trigger_action = None


# ----------------------------
# Shared helper functions
# ----------------------------
def set_processing(message="Processing..."):
    st.session_state.processing = True
    st.session_state.status_type = "warning"
    st.session_state.status_msg = f"⏳ {message}"


def set_success(message):
    st.session_state.processing = False
    st.session_state.status_type = "success"
    st.session_state.status_msg = f"✅ {message}"


def set_error(message):
    st.session_state.processing = False
    st.session_state.status_type = "error"
    st.session_state.status_msg = f"❌ {message}"


def set_info(message):
    st.session_state.status_type = "info"
    st.session_state.status_msg = message


def clear_status():
    st.session_state.status_type = None
    st.session_state.status_msg = ""


# ----------------------------
# Global status display
# ----------------------------
if st.session_state.status_msg:
    if st.session_state.status_type == "success":
        st.success(st.session_state.status_msg)
    elif st.session_state.status_type == "error":
        st.error(st.session_state.status_msg)
    elif st.session_state.status_type == "warning":
        st.warning(st.session_state.status_msg)
    else:
        st.info(st.session_state.status_msg)

if st.session_state.last_action:
    st.caption(f"Last action: {st.session_state.last_action}")