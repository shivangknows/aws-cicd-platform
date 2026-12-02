"""
A Streamlit web front-end for the same dictionary/brute-force recovery
engine used by password_recovery.py (CLI version). Deploy this on
Streamlit Community Cloud to get a shareable live link.

ETHICAL NOTE: Upload ONLY files you created yourself, with passwords you
chose yourself. This app must not be used against files you do not own
or are not explicitly authorised to test.
"""

import os
import string
import tempfile
import time

import streamlit as st

from password_recovery import (
    recover_password,
    load_dictionary,
    brute_force_candidates,
)

st.set_page_config(page_title="Password Recovery Tool (CSL-G17)", page_icon="🔐", layout="centered")

st.title("🔐 Password Recovery Tool")
st.caption("For Own ZIP/PDF Files — CSL-G17 · Cyber Security Lab (7CS4-22) · Shivang Mudgal (23ESKCS808)")

st.warning(
    "⚠️ **Ethical use only.** Upload ONLY a ZIP or PDF file you created yourself, "
    "protected with a password you chose yourself, purely for learning. "
    "Do not use this tool on any file, account or system you do not own or are "
    "not explicitly authorised to test."
)

# ----------------------------------------------------------------------
# File upload
# ----------------------------------------------------------------------
uploaded_file = st.file_uploader("Upload your own protected ZIP or PDF file", type=["zip", "pdf"])

file_type = None
if uploaded_file is not None:
    file_type = "zip" if uploaded_file.name.lower().endswith(".zip") else "pdf"
    st.success(f"Loaded: **{uploaded_file.name}** ({file_type.upper()})")

st.divider()

# ----------------------------------------------------------------------
# Attack configuration
# ----------------------------------------------------------------------
mode = st.radio("Attack mode", ["Dictionary Attack", "Brute-Force Attack"], horizontal=True)
threads = st.slider("Number of threads", 1, 8, 4)

wordlist_path = None
charset = None
max_len = None

if mode == "Dictionary Attack":
    wl_option = st.radio(
        "Wordlist source", ["Use built-in wordlist.txt", "Upload my own wordlist"], horizontal=True
    )
    if wl_option == "Use built-in wordlist.txt":
        wordlist_path = "wordlist.txt"
        if os.path.exists(wordlist_path):
            st.caption(f"Loaded {len(load_dictionary(wordlist_path))} passwords from built-in wordlist.")
        else:
            st.error("wordlist.txt not found next to this script.")
    else:
        wl_file = st.file_uploader("Upload wordlist (.txt, one password per line)", type=["txt"], key="wl")
        if wl_file is not None:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".txt")
            tmp.write(wl_file.read())
            tmp.close()
            wordlist_path = tmp.name
            st.caption(f"Loaded {len(load_dictionary(wordlist_path))} passwords from uploaded wordlist.")
else:
    charset_choice = st.selectbox("Character set", ["lowercase + digits (a-z0-9)", "lowercase only (a-z)"])
    charset = (string.ascii_lowercase + string.digits) if "digits" in charset_choice else string.ascii_lowercase
    max_len = st.slider("Max password length", 1, 6, 4)
    keyspace = sum(len(charset) ** l for l in range(1, max_len + 1))
    st.caption(f"Keyspace size: {keyspace:,} combinations (charset size={len(charset)})")
    if max_len >= 5:
        st.info("Lengths of 5+ can take a long time on free hosting. Keep it short for a live demo.")

st.divider()

run = st.button("🚀 Start Recovery", type="primary", disabled=(uploaded_file is None))

# ----------------------------------------------------------------------
# Run the attack
# ----------------------------------------------------------------------
if run and uploaded_file is not None:
    suffix = ".zip" if file_type == "zip" else ".pdf"
    tmp_target = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp_target.write(uploaded_file.getbuffer())
    tmp_target.close()
    target_path = tmp_target.name

    try:
        if mode == "Dictionary Attack":
            if not wordlist_path or not os.path.exists(wordlist_path):
                st.error("Please provide a valid wordlist first.")
                st.stop()
            candidates = load_dictionary(wordlist_path)
        else:
            candidates = brute_force_candidates(charset, max_len)

        with st.spinner(f"Running {mode.lower()} with {threads} thread(s)... please wait."):
            password, elapsed, attempts = recover_password(target_path, file_type, candidates, threads)

        st.divider()
        if password:
            st.success(f"✅ **Password found:** `{password}`")
        else:
            st.error("❌ Password not found within the given search space.")

        col1, col2, col3 = st.columns(3)
        col1.metric("Attempts", f"{attempts:,}")
        col2.metric("Time taken", f"{elapsed:.3f} s")
        col3.metric("Speed", f"{attempts/elapsed:,.1f} /s" if elapsed > 0 else "—")

    finally:
        if os.path.exists(target_path):
            os.unlink(target_path)

st.divider()
st.caption("Built for Cyber Security Lab (7CS4-22) Mini Project — SKIT, Jaipur, 2026-27")