"""
modules/educational/render.py
Renders the Educational Content Generator tab inside the unified dashboard.
All st.session_state keys prefixed with 'edu_'.
"""

import streamlit as st

from modules.educational.generator import (
    generate_procedure_summary,
    generate_teaching_notes,
    generate_presentation_content,
    generate_learning_module,
    chat_followup,
)
from modules.educational.exporter import export_pdf, export_pptx


def _init():
    defaults = {
        "edu_generated":       False,
        "edu_transcript":      "",
        "edu_procedure_name":  "",
        "edu_specialty":       "General Surgery",
        "edu_output_summary":  "",
        "edu_output_teaching": "",
        "edu_output_ppt":      "",
        "edu_output_module":   "",
        "edu_chat_history":    [],
        "edu_chat_display":    [],
        "edu_pdf_bytes":       None,
        "edu_pptx_bytes":      None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def render():
    _init()

    st.markdown("### 🎓 Educational Content Generator")
    st.caption("AI Capability 3 · Sarvam-30B · Multilingual (EN / TA / HI)")

    # ── Sidebar inputs ──────────────────────────────────────
    with st.sidebar:
        st.markdown("---")
        st.markdown("#### 🎓 Educational Config")

        procedure_name = st.text_input(
            "Procedure Name",
            placeholder="e.g. Mandibular Nerve Block",
            value=st.session_state.edu_procedure_name,
            key="edu_proc_name_input",
        )
        specialty = st.selectbox(
            "Specialty",
            ["General Surgery", "Dentistry", "ENT", "Ophthalmology",
             "Dermatology", "Plastic Surgery", "Orthopedics", "Cardiology",
             "Neurology", "Gynaecology", "Radiology", "Other"],
            key="edu_specialty_input",
        )
        st.session_state.edu_procedure_name = procedure_name
        st.session_state.edu_specialty      = specialty

        st.divider()
        st.markdown("**Outputs to generate**")
        gen_summary  = st.checkbox("📄 Procedure Summary",    value=True, key="edu_g1")
        gen_teaching = st.checkbox("📚 Teaching Notes",       value=True, key="edu_g2")
        gen_ppt      = st.checkbox("📊 Presentation Content", value=True, key="edu_g3")
        gen_module   = st.checkbox("🎓 Learning Module",      value=True, key="edu_g4")

        if st.button("🔄 Reset", use_container_width=True, key="edu_reset"):
            for k in ["edu_generated", "edu_transcript", "edu_output_summary",
                      "edu_output_teaching", "edu_output_ppt", "edu_output_module",
                      "edu_chat_history", "edu_chat_display", "edu_pdf_bytes", "edu_pptx_bytes"]:
                st.session_state[k] = (
                    [] if "history" in k or "display" in k
                    else False if k == "edu_generated"
                    else None if "bytes" in k
                    else ""
                )
            st.rerun()

    # ── Inner tabs ──────────────────────────────────────────
    tab_in, tab_out, tab_chat, tab_export = st.tabs([
        "📥 Input", "📤 Outputs", "💬 Chat", "⬇️ Export"
    ])

    # ── INPUT ───────────────────────────────────────────────
    with tab_in:
        st.markdown("#### Procedure transcript or clinical document")

        input_mode = st.radio(
            "Mode", ["✏️ Paste Text", "📄 Upload PDF"],
            horizontal=True, label_visibility="collapsed", key="edu_mode",
        )

        if input_mode == "📄 Upload PDF":
            uploaded_pdf = st.file_uploader("Upload PDF", type=["pdf"], key="edu_pdf_up")
            if uploaded_pdf is not None:
                with st.spinner("Extracting text from PDF…"):
                    try:
                        import pdfplumber, io as _io
                        pdf_bytes = uploaded_pdf.read()
                        pages = []
                        with pdfplumber.open(_io.BytesIO(pdf_bytes)) as pdf:
                            for page in pdf.pages:
                                t = page.extract_text()
                                if t:
                                    pages.append(t.strip())
                        extracted = "\n\n".join(pages)
                        if extracted.strip():
                            st.session_state.edu_transcript = extracted
                            st.success(f"✅ Extracted {len(pages)} page(s)")
                        else:
                            st.error("No text found. Try pasting manually.")
                    except Exception as e:
                        st.error(f"PDF extraction failed: {e}")

            if st.session_state.edu_transcript:
                edited = st.text_area(
                    "Extracted content (editable)",
                    value=st.session_state.edu_transcript,
                    height=220,
                    key="edu_pdf_edit",
                )
                st.session_state.edu_transcript = edited
        else:
            col1, _ = st.columns([1, 3])
            with col1:
                if st.button("📋 Load Sample", key="edu_sample"):
                    st.session_state.edu_transcript = (
                        "Patient: 32-year-old male. Procedure: Inferior alveolar nerve block (IANB) "
                        "for extraction of lower left second molar (tooth 37). "
                        "Patient seated upright. Topical anaesthetic (20% benzocaine) applied for 60s. "
                        "27-gauge long needle inserted at pterygomandibular raphae. Aspiration negative. "
                        "2ml of 2% lignocaine with 1:100,000 adrenaline deposited slowly. "
                        "Patient reported numbness of lower lip within 3 minutes. "
                        "Extraction proceeded without complication. "
                        "Post-op: avoid hot food 2h, soft diet, analgesics as needed. "
                        "Patient discharged stable."
                    )
                    st.rerun()

            transcript_input = st.text_area(
                "Transcript",
                value=st.session_state.edu_transcript,
                height=220,
                placeholder="Paste transcript… (Tamil / Hindi / English supported)",
                key="edu_text_input",
                label_visibility="collapsed",
            )
            st.session_state.edu_transcript = transcript_input

        st.markdown("---")
        can_generate = (
            st.session_state.edu_transcript.strip()
            and procedure_name.strip()
            and any([gen_summary, gen_teaching, gen_ppt, gen_module])
        )

        if not can_generate:
            if not st.session_state.edu_transcript.strip():
                st.info("Paste a transcript above or upload a PDF.")
            elif not procedure_name.strip():
                st.info("Enter the Procedure Name in the sidebar.")
            else:
                st.info("Select at least one output type in the sidebar.")

        if st.button(
            "🚀 Generate Educational Content",
            disabled=not can_generate,
            use_container_width=True,
            key="edu_gen_btn",
        ):
            context = (
                f"Procedure: {procedure_name}\n"
                f"Specialty: {specialty}\n\n"
                f"Transcript:\n{st.session_state.edu_transcript.strip()}"
            )
            total = sum([gen_summary, gen_teaching, gen_ppt, gen_module])
            progress = st.progress(0, text="Starting…")
            step = 0

            try:
                if gen_summary:
                    progress.progress(step / total, text="📄 Generating Summary…")
                    st.session_state.edu_output_summary = generate_procedure_summary(context)
                    step += 1
                if gen_teaching:
                    progress.progress(step / total, text="📚 Generating Teaching Notes…")
                    st.session_state.edu_output_teaching = generate_teaching_notes(context)
                    step += 1
                if gen_ppt:
                    progress.progress(step / total, text="📊 Generating Presentation…")
                    st.session_state.edu_output_ppt = generate_presentation_content(context)
                    step += 1
                if gen_module:
                    progress.progress(step / total, text="🎓 Generating Learning Module…")
                    st.session_state.edu_output_module = generate_learning_module(context)
                    step += 1

                progress.progress(1.0, text="✅ All outputs ready!")
                st.session_state.edu_generated = True
                st.session_state.edu_chat_history = [{
                    "role": "system",
                    "content": (
                        f"The user has generated educational content for: {procedure_name} ({specialty}). "
                        f"Transcript (first 500 chars): {st.session_state.edu_transcript[:500]}…"
                    ),
                }]
                st.success("✅ Done! Go to the **Outputs** tab.")
            except ValueError as e:
                st.error(f"Config error: {e}")
            except RuntimeError as e:
                st.error(f"API error: {e}")

    # ── OUTPUTS ─────────────────────────────────────────────
    with tab_out:
        if not st.session_state.edu_generated:
            st.info("Generate content first from the Input tab.")
        else:
            labels, contents = [], []
            for lbl, key in [
                ("📄 Summary",       "edu_output_summary"),
                ("📚 Teaching Notes","edu_output_teaching"),
                ("📊 Presentation",  "edu_output_ppt"),
                ("🎓 Module",        "edu_output_module"),
            ]:
                if st.session_state[key]:
                    labels.append(lbl)
                    contents.append(st.session_state[key])

            if labels:
                out_tabs = st.tabs(labels)
                for i, (ot, content) in enumerate(zip(out_tabs, contents)):
                    with ot:
                        st.markdown(content)

    # ── CHAT ────────────────────────────────────────────────
    with tab_chat:
        if not st.session_state.edu_generated:
            st.info("Generate content first, then ask follow-up questions here.")
        else:
            st.markdown(f"Chatting about **{procedure_name}** ({specialty})")

            for role, text in st.session_state.edu_chat_display:
                if role == "user":
                    st.markdown(f"**👤 You:** {text}")
                else:
                    st.markdown(f"**🤖 MEDLENS:** {text}")

            with st.form("edu_chat_form", clear_on_submit=True):
                col_in, col_btn = st.columns([5, 1])
                with col_in:
                    user_q = st.text_input(
                        "Question",
                        label_visibility="collapsed",
                        placeholder="Ask anything… ",
                    )
                with col_btn:
                    send = st.form_submit_button("Send ➤", use_container_width=True)

            if send and user_q.strip():
                st.session_state.edu_chat_display.append(("user", user_q.strip()))
                st.session_state.edu_chat_history.append({"role": "user", "content": user_q.strip()})
                with st.spinner("Thinking…"):
                    try:
                        reply = chat_followup(st.session_state.edu_chat_history)
                    except RuntimeError as e:
                        reply = f"⚠️ {e}"
                st.session_state.edu_chat_display.append(("assistant", reply))
                st.session_state.edu_chat_history.append({"role": "assistant", "content": reply})
                st.rerun()

    # ── EXPORT ──────────────────────────────────────────────
    with tab_export:
        if not st.session_state.edu_generated:
            st.info("Generate content first.")
        else:
            col_a, col_b = st.columns(2)

            with col_a:
                st.markdown("##### 📄 PDF — All Outputs")
                if st.button("Generate PDF", use_container_width=True, key="edu_gen_pdf"):
                    sections = {}
                    if st.session_state.edu_output_summary:
                        sections["Procedure Summary"]    = st.session_state.edu_output_summary
                    if st.session_state.edu_output_teaching:
                        sections["Teaching Notes"]       = st.session_state.edu_output_teaching
                    if st.session_state.edu_output_ppt:
                        sections["Presentation Content"] = st.session_state.edu_output_ppt
                    if st.session_state.edu_output_module:
                        sections["Learning Module Draft"] = st.session_state.edu_output_module
                    try:
                        st.session_state.edu_pdf_bytes = export_pdf(sections)
                    except Exception as e:
                        st.error(f"PDF failed: {e}")

                if st.session_state.edu_pdf_bytes:
                    st.download_button(
                        "⬇️ Download PDF",
                        data=st.session_state.edu_pdf_bytes,
                        file_name=f"MEDLENS_{procedure_name.replace(' ', '_')}_Educational.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        key="edu_dl_pdf",
                    )

            with col_b:
                st.markdown("##### 📊 PPTX — Presentation")
                if st.session_state.edu_output_ppt:
                    if st.button("Generate PPTX", use_container_width=True, key="edu_gen_pptx"):
                        try:
                            st.session_state.edu_pptx_bytes = export_pptx(
                                st.session_state.edu_output_ppt, procedure_name
                            )
                        except Exception as e:
                            st.error(f"PPTX failed: {e}")
                    if st.session_state.edu_pptx_bytes:
                        st.download_button(
                            "⬇️ Download PPTX",
                            data=st.session_state.edu_pptx_bytes,
                            file_name=f"MEDLENS_{procedure_name.replace(' ', '_')}_Presentation.pptx",
                            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                            use_container_width=True,
                            key="edu_dl_pptx",
                        )
                else:
                    st.warning("Enable Presentation Content in the sidebar first.")
