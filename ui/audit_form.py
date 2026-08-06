import streamlit as st
from typing import Tuple

def render_audit_form() -> Tuple[str, bool]:
    """
    Render the audit input form.
    
    Returns:
        Tuple of (url, run_clicked)
    """
    st.subheader("Enter Website URL")
    
    url = st.text_input(
        "Website URL to Audit",
        placeholder="https://www.example.com",
        help="Enter the full URL including https://"
    )
    
    col1, col2 = st.columns([1, 4])
    with col1:
        run_clicked = st.button("🔍 Run Audit", type="primary")
    
    return url, run_clicked
