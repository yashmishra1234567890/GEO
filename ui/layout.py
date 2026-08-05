import streamlit as st

def setup_layout():
    st.set_page_config(
        page_title="GEO Auditor | AI Visibility Audit",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Inject custom CSS for better spacing and premium feel
    st.markdown("""
        <style>
        .main-header { font-size: 2.5rem; font-weight: 800; margin-bottom: 0; }
        .sub-header { color: #64748b; margin-top: 0; }
        .stTabs [data-baseweb="tab-list"] { gap: 24px; }
        .stTabs [data-baseweb="tab"] { padding: 10px 20px; }
        .metric-card { 
            background: #f8fafc; 
            padding: 20px; 
            border-radius: 10px; 
            border: 1px solid #e2e8f0; 
            text-align: center;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("About GEO Auditor")
        st.markdown("""
        **Generative Engine Optimization (GEO)** is the new SEO. 
        
        This tool analyzes your website to see if AI engines like ChatGPT and Perplexity can read, understand, and cite your business.
        
        ---
        **Engine Status:** 🟢 Online  
        **Version:** 1.0.0  
        **Architecture:** Rule-Based + LLM Fallback
        """)