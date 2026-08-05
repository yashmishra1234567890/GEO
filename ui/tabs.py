import streamlit as st
import json
from src.models import AuditResult

def render_results_tabs(audit: AuditResult, html_path: str, json_path: str):
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "🔍 Detailed Findings", "📄 Full HTML Report", "⚙️ Raw Data"])
    
    # ==========================================
    # TAB 1: OVERVIEW
    # ==========================================
    with tab1:
        st.subheader("Executive Summary")
        st.info(audit.executive_summary.overall_message)
        
        # Overall Score Metric
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            pct = int((audit.overall_score / audit.max_possible_score) * 100)
            st.metric("Overall AI Visibility Score", f"{int(audit.overall_score)} / {int(audit.max_possible_score)}")
            st.progress(pct / 100)
            
        st.markdown("---")
        
        # Category Breakdown
        st.subheader("Category Breakdown")
        cols = st.columns(3)
        for i, cat in enumerate(audit.category_scores):
            with cols[i]:
                cat_pct = int((cat.score / cat.weight) * 100) if cat.weight > 0 else 0
                st.markdown(f"""
                <div class="metric-card">
                    <h3 style="margin:0; font-size:16px; color:#64748b;">{cat.name}</h3>
                    <h2 style="margin:5px 0; font-size:28px;">{int(cat.score)} <span style="font-size:16px; color:#94a3b8;">/ {int(cat.weight)}</span></h2>
                </div>
                """, unsafe_allow_html=True)
                st.progress(cat_pct / 100)
                
        # Priority Actions
        st.markdown("---")
        st.subheader("🚀 Priority Actions (Do These First)")
        
        # Extract top fixes
        all_fixes = []
        for cat in audit.category_scores:
            for f in cat.findings:
                all_fixes.extend(f.fixes)
                
        top_fixes = sorted(all_fixes, key=lambda x: x.priority)[:3]
        
        for fix in top_fixes:
            st.success(f"**{fix.action}** (Impact: {fix.impact} | Effort: {fix.effort})")

    # ==========================================
    # TAB 2: DETAILED FINDINGS
    # ==========================================
    with tab2:
        st.subheader("Diagnostic Findings")
        
        for cat in audit.category_scores:
            if cat.findings:
                st.markdown(f"### {cat.name}")
                for finding in cat.findings:
                    # Severity Badge
                    if finding.severity == "Critical":
                        color = "🔴"
                    elif finding.severity == "Warning":
                        color = "🟠"
                    else:
                        color = "🔵"
                        
                    with st.expander(f"{color} **{finding.title}** (-{finding.deduction} pts)"):
                        # Evidence
                        for ev in finding.evidence:
                            st.markdown(f"**Element:** `{ev.element}`")
                            st.markdown(f"**❌ What we found:** {ev.found}")
                            st.markdown(f"**✅ What AI expects:** {ev.expected}")
                            if ev.snippet:
                                st.code(ev.snippet, language="html")
                            st.markdown("---")
                            
                        # Fixes
                        for fix in finding.fixes:
                            st.markdown(f"**🛠️ Fix:** {fix.action}")
                            st.markdown(f"*{fix.explanation}*")
                            if fix.copy_paste_code:
                                st.markdown("**Copy & Paste This:**")
                                st.code(fix.copy_paste_code, language="html")

    # ==========================================
    # TAB 3: HTML REPORT PREVIEW & DOWNLOAD
    # ==========================================
    with tab3:
        st.subheader("Standalone Client Report")
        st.markdown("This is the premium, shareable HTML report you can send to the business owner.")
        
        try:
            with open(html_path, 'r', encoding='utf-8') as f:
                html_data = f.read()
                
            # Preview in iframe (using streamlit components)
            import streamlit.components.v1 as components
            components.html(html_data, height=800, scrolling=True)
            
            st.download_button(
                label="⬇️ Download HTML Report",
                data=html_data,
                file_name=html_path.split('/')[-1],
                mime="text/html",
                type="primary"
            )
        except Exception as e:
            st.error(f"Could not load HTML report: {e}")

    # ==========================================
    # TAB 4: RAW JSON DATA
    # ==========================================
    with tab4:
        st.subheader("Raw Audit Data (JSON)")
        st.markdown("For developers and debugging. This contains the exact extracted `PageData` and all `Findings`.")
        
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                json_data = f.read()
                
            st.json(json.loads(json_data))
            
            st.download_button(
                label="⬇️ Download Raw JSON",
                data=json_data,
                file_name=json_path.split('/')[-1],
                mime="application/json"
            )
        except Exception as e:
            st.error(f"Could not load JSON data: {e}")