import streamlit as st
from dotenv import load_dotenv
from src.pipeline import run_audit
from src.reporting.html_report import generate_html_report
from src.reporting.json_export import export_json
from ui.layout import setup_layout
from ui.audit_form import render_audit_form
from ui.tabs import render_results_tabs

# Load environment variables from .env file
load_dotenv()

def main():
    setup_layout()
    
    st.title("🔍 GEO Auditor")
    st.markdown("Discover why AI engines (ChatGPT, Perplexity, Gemini) are ignoring your website.")
    
    # 1. Get User Input
    url, run_clicked = render_audit_form()
    
    # 2. Handle Audit Execution
    if run_clicked and url:
        with st.status(f"Auditing {url}...", expanded=True) as status:
            st.write("🔎 Fetching website content...")
            st.write("🧹 Cleaning DOM and extracting data...")
            st.write("🤖 Running AI Readability checks...")
            st.write("🏢 Running Entity Clarity checks...")
            st.write("📊 Running Citeability checks...")
            st.write("📝 Generating Executive Summary...")
            
            try:
                # Call the actual backend engine
                audit_result = run_audit(url, use_llm=True)
                
                # Generate files for download
                html_path = generate_html_report(audit_result)
                json_path = export_json(audit_result)
                
                # Store in session state
                st.session_state['audit_result'] = audit_result
                st.session_state['html_path'] = html_path
                st.session_state['json_path'] = json_path
                
                status.update(label="✅ Audit Completed!", state="complete", expanded=False)
            except Exception as e:
                st.error(f"❌ Audit failed: {str(e)}")
                status.update(label="❌ Audit Failed", state="error", expanded=True)
                return

    # 3. Render Results if available in session state
    if 'audit_result' in st.session_state:
        render_results_tabs(
            st.session_state['audit_result'],
            st.session_state['html_path'],
            st.session_state['json_path']
        )

if __name__ == "__main__":
    main()