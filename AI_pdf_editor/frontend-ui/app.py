import streamlit as st
import requests

st.set_page_config(page_title="AI Document Agent", page_icon="🤖")

st.title("🤖 AI Document Remediation Agent")
st.markdown("---")

# UI Components
uploaded_file = st.file_uploader("Upload PDF Document", type="pdf")
user_requirements = st.text_area(
    "Describe your changes:", 
    placeholder="e.g., Update the contract date to 2026-05-07 and change the site manager to John Doe."
)

if st.button("Execute AI Agent"):
    if uploaded_file and user_requirements:
        with st.spinner("Agent is analyzing the document and applying edits..."):
            
            # K8s Internal DNS for the backend service
            # Format: http://<service-name>.<namespace>.svc.cluster.local/endpoint
            backend_url = "http://pdf-editor-service.ai-agent-system.svc.cluster.local/process-pdf"
            
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
            payload = {"requirements": user_requirements}
            
            try:
                # Increased timeout for LLM processing
                response = requests.post(backend_url, files=files, data=payload, timeout=180)
                
                if response.status_code == 200:
                    st.success("Remediation successful!")
                    
                    # provide download button for the binary content received
                    st.download_button(
                        label="📥 Download Updated PDF",
                        data=response.content,
                        file_name=f"AI_Edited_{uploaded_file.name}",
                        mime="application/pdf"
                    )
                else:
                    st.error(f"Backend Error: {response.status_code}")
                    st.write(response.text)
                    
            except requests.exceptions.ConnectionError:
                st.error("Connection Error: Is the backend 'pdf-editor-service' running in the cluster?")
            except Exception as e:
                st.error(f"An unexpected error occurred: {e}")
    else:
        st.warning("Please upload a file and enter requirements first.")

st.markdown("---")
st.caption("Secured Enterprise AI Agent - Deployed on Kubernetes")
