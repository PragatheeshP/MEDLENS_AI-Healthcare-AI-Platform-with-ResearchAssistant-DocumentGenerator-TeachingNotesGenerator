"""
modules/clinical/render.py
Renders the Clinical Documentation tab inside the unified dashboard.
All st.session_state keys are prefixed with 'clin_' to avoid collisions.
"""

import json
import os
from datetime import datetime

import streamlit as st

from modules.clinical.graph import app_graph
from modules.clinical.state import ClinicalDocState
from shared.config import SPECIALTIES


def render():
    # ── Session state init ──────────────────────────────────
    if "clin_workflow_state" not in st.session_state:
        st.session_state.clin_workflow_state = None
    if "clin_stage" not in st.session_state:
        st.session_state.clin_stage = "input"

    st.markdown("### 🏥 Clinical Documentation Generator")
    st.caption("AI Capability 2 · LangGraph · Groq llama-4-scout (vision) + llama-3.3-70b")

    # ── Sidebar inputs ──────────────────────────────────────
    with st.sidebar:
        st.markdown("---")
        st.markdown("#### 🏥 Clinical Config")

        patient_id  = st.text_input("Patient ID",    "PT-2026-351", key="clin_patient_id")
        doctor_id   = st.text_input("Doctor ID",     "DR-ANDREW-011", key="clin_doctor_id")
        doctor_name = st.text_input("Doctor Name",   "Dr. Andrew", key="clin_doctor_name")

        specialty = st.selectbox("Specialty", SPECIALTIES, key="clin_specialty")
        procedure_type = st.text_input("Procedure Type", "Appendectomy", key="clin_proc_type")
        department     = st.text_input("Department",     "General Surgery", key="clin_dept")

        st.divider()
        st.markdown("**Transcript (JSON)**")
        transcript_json = st.text_area(
            "Transcript",
            value=json.dumps({
                "segments": [
                    {"id": "seg_1", "start_time": 0,   "text": "Patient positioned supine. Consent verified. Pre-op antibiotics administered."},
                    {"id": "seg_2", "start_time": 120, "text": "Incision made at McBurney's point. Peritoneum entered. Appendix identified and inflamed."},
                    {"id": "seg_3", "start_time": 300, "text": "Appendix ligated at base and removed. Specimen sent to pathology."},
                    {"id": "seg_4", "start_time": 450, "text": "Hemostasis achieved. Abdomen closed in layers. Skin stapled."},
                    {"id": "seg_5", "start_time": 600, "text": "Post-op instructions given. Patient stable. Discharge planned for tomorrow."},
                ],
                "medical_terms": ["appendectomy", "McBurney's point", "peritoneum", "hemostasis"],
                "speakers": {"DR-SMITH-001": "Surgeon", "ASSIST-001": "Assistant"},
            }, indent=2),
            height=180,
            key="clin_transcript",
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("**Media Upload**")
        uploaded_files = st.file_uploader(
            "Images / Videos",
            type=["jpg", "jpeg", "png", "mp4", "mov"],
            accept_multiple_files=True,
            key="clin_media",
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("**Consent**")
        patient_consent    = st.checkbox("Patient Consent",       value=True, key="clin_c1")
        data_proc_consent  = st.checkbox("Data Processing Consent", value=True, key="clin_c2")
        ai_consent         = st.checkbox("AI Documentation Consent", value=True, key="clin_c3")

    # ── Main panel tabs ─────────────────────────────────────
    t1, t2, t3, t4 = st.tabs([
        "1️⃣ Ingestion",
        "2️⃣ AI Generation",
        "3️⃣ Doctor Review",
        "4️⃣ Distribution",
    ])

    # ── TAB 1: Ingestion ────────────────────────────────────
    with t1:
        st.subheader("Ingestion & Pre-processing")

        if st.button("🚀 Run Ingestion", type="primary", key="clin_ingest_btn"):
            media_paths = []
            if uploaded_files:
                os.makedirs("uploads", exist_ok=True)
                for file in uploaded_files:
                    path = f"uploads/{file.name}"
                    with open(path, "wb") as fh:
                        fh.write(file.getvalue())
                    media_paths.append(path)

            initial_state: ClinicalDocState = {
                "transcript":          json.loads(transcript_json),
                "procedure_metadata":  {
                    "patient_id":   patient_id,
                    "doctor_id":    doctor_id,
                    "doctor_name":  doctor_name,
                    "specialty":    specialty,
                    "procedure_type": procedure_type,
                    "department":   department,
                    "consent": {
                        "patient_consent":           patient_consent,
                        "data_processing_consent":   data_proc_consent,
                        "ai_documentation_consent":  ai_consent,
                    },
                    "allergies":       ["Penicillin"],
                    "medical_history": ["Hypertension"],
                },
                "media_paths":         media_paths,
                "consent_verified":    False,
                "validation_errors":   [],
                "preprocessed_media":  [],
                "enriched_context":    {},
                "temporal_map":        {},
                "selected_template":   "",
                "template_confidence": 0.0,
                "template_prompt":     "",
                "procedure_phases":    {},
                "visual_insights":     [],
                "clinical_draft":      {},
                "annotated_draft":     {},
                "draft_id":            "",
                "doctor_approved":     None,
                "doctor_edits":        None,
                "version":             1,
                "approval_timestamp":  None,
                "rejection_reason":    None,
                "approved_document":   {},
                "exports":             {},
                "downstream_status":   {},
                "error":               None,
            }

            with st.spinner("Running ingestion pipeline…"):
                result = app_graph.invoke(initial_state)
                st.session_state.clin_workflow_state = result

            if result.get("error"):
                st.error(f"❌ {result['error']}")
            else:
                st.success("✅ Ingestion complete!")
                st.json({
                    "draft_id":               result["draft_id"],
                    "consent_verified":       result["consent_verified"],
                    "validation_errors":      result["validation_errors"],
                    "preprocessed_media_count": len(result["preprocessed_media"]),
                    "enriched_context":       result["enriched_context"],
                })

    # ── TAB 2: AI Generation ────────────────────────────────
    with t2:
        st.subheader("AI Core Engine")
        state = st.session_state.clin_workflow_state

        if state and state.get("draft_id"):
            if st.button("⚡ Generate AI Draft", type="primary", key="clin_gen_btn"):
                with st.spinner("Running AI engine… (30-60 seconds)"):
                    result = app_graph.invoke(state)
                    st.session_state.clin_workflow_state = result

                if result.get("error") and not result.get("annotated_draft"):
                    st.error(f"❌ {result['error']}")
                else:
                    st.success("✅ AI Draft Generated!")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.subheader("Template Selection")
                        st.info(f"**Specialty:** {result['selected_template']}")
                        st.info(f"**Confidence:** {result['template_confidence']:.2f}")
                        st.info(f"**Draft ID:** {result['draft_id']}")
                    with col2:
                        st.subheader("Visual Insights")
                        for v in result.get("visual_insights", []):
                            with st.expander(f"Frame @ {v['timestamp']}s"):
                                if os.path.exists(v["frame_path"]):
                                    st.image(v["frame_path"], use_container_width=True)
                                st.caption(v["insight"])

                    st.subheader("Generated Clinical Documents")
                    for doc_type, content in result["clinical_draft"].items():
                        with st.expander(doc_type):
                            st.markdown(content)
        else:
            st.info("Complete Step 1 (Ingestion) first.")

    # ── TAB 3: Doctor Review ────────────────────────────────
    with t3:
        st.subheader("Synchronous Review & Approval")
        state = st.session_state.clin_workflow_state

        if state and state.get("annotated_draft"):
            st.caption(f"Draft ID: {state['draft_id']} | Confidence: {state['template_confidence']:.2f}")

            edited_sections = {}
            for doc_type, content in state["annotated_draft"]["sections"].items():
                edited_sections[doc_type] = st.text_area(
                    f"Edit: {doc_type}", value=content, height=150, key=f"clin_edit_{doc_type}"
                )

            doctor_addendum = st.text_area(
                "Doctor Addendum / Corrections",
                value=state.get("doctor_edits", ""),
                height=100,
                key="clin_addendum",
            )

            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ APPROVE", type="primary", use_container_width=True, key="clin_approve"):
                    state["doctor_approved"]    = True
                    state["doctor_edits"]       = doctor_addendum
                    state["approval_timestamp"] = datetime.now().isoformat()
                    state["annotated_draft"]["sections"] = edited_sections

                    with st.spinner("Finalizing…"):
                        result = app_graph.invoke(state)
                        st.session_state.clin_workflow_state = result

                    if result.get("approved_document"):
                        st.success("✅ Document Approved and Finalized!")
                    else:
                        st.error("Finalization failed")
            with col2:
                if st.button("❌ REJECT", type="secondary", use_container_width=True, key="clin_reject"):
                    state["doctor_approved"]  = False
                    state["rejection_reason"] = "Requires revision"
                    st.session_state.clin_workflow_state = state
                    st.error("❌ Rejected. Returned to queue.")
        else:
            st.info("Complete Step 2 (AI Generation) first.")

    # ── TAB 4: Distribution ─────────────────────────────────
    with t4:
        st.subheader("Distribution & Export")
        state = st.session_state.clin_workflow_state

        if state and state.get("approved_document"):
            if st.button("📤 Run Export", type="primary", key="clin_export_btn"):
                with st.spinner("Generating exports…"):
                    result = app_graph.invoke(state)
                    st.session_state.clin_workflow_state = result

                st.success("✅ Export Complete!")
                exports = result.get("exports", {})
                c1, c2, c3 = st.columns(3)
                for col, fmt, label in [(c1, "pdf", "📄 PDF"), (c2, "word", "📝 Word"), (c3, "excel", "📊 Excel")]:
                    with col:
                        path = exports.get(fmt, "")
                        if path and os.path.exists(path):
                            st.markdown(f"**{label}**")
                            with open(path, "rb") as fh:
                                st.download_button(
                                    f"Download {fmt.upper()}",
                                    fh,
                                    file_name=os.path.basename(path),
                                    key=f"clin_dl_{fmt}",
                                )

                st.subheader("Downstream Interface Status")
                for iface, data in result.get("downstream_status", {}).items():
                    with st.expander(iface):
                        st.json(data)
        else:
            st.info("Complete Step 3 (Approval) first.")
