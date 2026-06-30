"""
modules/research/render.py
Renders the Research Assistant tab inside the unified dashboard.
All st.session_state keys prefixed with 'res_'.
"""

import os
import tempfile

import streamlit as st

from modules.research import db, pipeline
from shared.config import PUBMED_EMAIL


def _init():
    defaults = {
        "res_chat_history":  [],
        "res_last_summary":  "",
        "res_last_doc_id":   None,
        "res_last_metadata": {},
        "res_last_entities": [],
        "res_last_tags":     [],
        "res_last_result":   None,
        "res_page":          "home",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def render():
    _init()

    # Ensure DB is initialised (idempotent)
    db.init_db()

    st.markdown("### 🔬 Research Assistant")
    st.caption("AI Capability 4 · Groq + ChromaDB + scispaCy · Case indexing, metadata extraction, literature tagging, summaries")

    # ── Top bar: search + links ─────────────────────────────
    col_search, col_links = st.columns([2, 3])
    with col_search:
        search_query = st.text_input(
            "Search",
            placeholder="e.g. diabetes treatment guidelines",
            label_visibility="collapsed",
            key="res_search",
        )
    with col_links:
        st.markdown("""
        <div style="text-align:right; padding-top:0.4rem; font-size:0.85rem;">
            <a href="https://pubmed.ncbi.nlm.nih.gov/" target="_blank">📚 PubMed</a> &nbsp;
            <a href="https://arxiv.org/" target="_blank">📄 arXiv</a> &nbsp;
            <a href="https://scholar.google.com/" target="_blank">🎓 Google Scholar</a> &nbsp;
            <a href="https://www.biorxiv.org/" target="_blank">🧬 bioRxiv</a>
        </div>
        """, unsafe_allow_html=True)

    if search_query.strip():
        with st.spinner("Searching indexed documents…"):
            try:
                results = pipeline.find_similar(search_query, n_results=5)
                docs    = results.get("documents", [[]])[0]
                metas   = results.get("metadatas", [[]])[0]
                if docs:
                    st.markdown("**Similar documents found:**")
                    for doc, meta in zip(docs, metas):
                        with st.expander(meta.get("title", "Untitled")):
                            st.write(doc[:600] + "…")
                else:
                    st.info("No similar documents indexed yet. Upload some first.")
            except Exception as e:
                st.warning(f"Search error: {e}")

    st.divider()

    # ── Sidebar: upload + nav + chat 
    with st.sidebar:
        st.markdown("---")
        st.markdown("#### 🔬 Research Config")

        uploaded = st.file_uploader(
            "Upload paper or case (PDF/TXT)",
            type=["pdf", "txt"],
            key="res_upload",
            label_visibility="collapsed",
        )
        doc_type     = st.radio("Type",   ["Paper", "Case"],                        horizontal=True, key="res_dtype")
        summary_type = st.selectbox("Detail", ["Quick summary", "Standard", "Detailed"], index=1, key="res_stype")
        summary_map  = {"Quick summary": "flash", "Standard": "standard", "Detailed": "detailed"}
        pubmed_email = st.text_input("Email (for PubMed lookup)", value=PUBMED_EMAIL or "", key="res_email")
        run_verify   = st.checkbox("Double-check facts", key="res_verify")

        if st.button(
            "✨ Summarize",
            type="primary",
            use_container_width=True,
            disabled=(uploaded is None),
            key="res_summarize_btn",
        ):
            suffix = ".pdf" if uploaded.name.lower().endswith(".pdf") else ".txt"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(uploaded.read())
                tmp_path = tmp.name

            with st.spinner("Reading and summarizing…"):
                try:
                    result = pipeline.ingest_document(
                        tmp_path,
                        doc_type=doc_type.lower(),
                        pubmed_email=pubmed_email or None,
                        summary_type=summary_map[summary_type],
                        run_verification=run_verify,
                    )
                    st.session_state.res_last_result   = result
                    st.session_state.res_last_doc_id   = result["document_id"]
                    st.session_state.res_last_metadata = result["metadata"]
                    st.session_state.res_last_entities = result["entities"]
                    st.session_state.res_last_tags     = result["tags"]
                    st.session_state.res_last_summary  = result["summary"]["content"]
                    st.session_state.res_page          = "results"
                    st.rerun()
                except Exception as exc:
                    st.error(f"Error: {exc}")
            os.remove(tmp_path)

        st.divider()
        if st.button("🏠 Home",         use_container_width=True, key="res_nav_home"):
            st.session_state.res_page = "home";    st.rerun()
        if st.button("🗂️ History",      use_container_width=True, key="res_nav_hist"):
            st.session_state.res_page = "history"; st.rerun()
        if st.button("📝 My Files",     use_container_width=True, key="res_nav_repo"):
            st.session_state.res_page = "repository"; st.rerun()

        st.divider()
        st.markdown("**🤖 Ask MEDLENS**")
        for msg in st.session_state.res_chat_history[-6:]:
            if msg["role"] == "user":
                st.markdown(f"**You:** {msg['content']}")
            else:
                st.markdown(f"**MEDLENS:** {msg['content']}")

        user_q = st.text_input("Ask about this document…", key="res_chat_q", label_visibility="collapsed")
        if st.button("Send", key="res_chat_send", use_container_width=True) and user_q:
            st.session_state.res_chat_history.append({"role": "user", "content": user_q})
            context = st.session_state.res_last_summary or "No document summarized yet."
            meta    = st.session_state.res_last_metadata
            context += f"\n\nMetadata: {str(meta)}"
            try:
                from modules.research.summarizer import _get_client
                client = _get_client()
                resp = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    max_tokens=500,
                    temperature=0.3,
                    messages=[
                        {"role": "system", "content": "You are MEDLENS, a medical research assistant. Answer ONLY from the provided document context."},
                        {"role": "user",   "content": f"Context:\n{context[:4000]}\n\nQuestion: {user_q}"},
                    ],
                )
                answer = resp.choices[0].message.content
            except Exception:
                answer = "Connection error. Check API key."
            st.session_state.res_chat_history.append({"role": "ai", "content": answer})
            st.rerun()

        if st.button("🗑️ Clear Chat", use_container_width=True, key="res_clear_chat"):
            st.session_state.res_chat_history = []
            st.rerun()

    # ── Main content area ───────────────────────────────────
    page = st.session_state.res_page

    if page == "home":
        st.markdown("## Welcome to MEDLENS Research Assistant")
        st.write("Upload a paper or case to get started.")
        c1, c2 = st.columns(2)
        with c1:
            st.metric("Papers Indexed", len(db.fetch_all_documents()))
        with c2:
            st.metric("My Drafts", len(db.fetch_repository_items()))
        st.info("💡 Upload a PDF or TXT on the left, choose Paper or Case, then click **Summarize**.")

    elif page == "results":
        result = st.session_state.res_last_result
        if not result:
            st.warning("No document processed yet.")
            st.session_state.res_page = "home"
            st.rerun()

        st.markdown("## 📝 Summary")
        st.markdown(result["summary"]["content"])

        meta    = result["metadata"]
        missing = [f for f, k in [
            ("DOI", "doi"), ("Authors", "authors"), ("PubMed ID", "pmid"),
            ("Journal", "journal"), ("Pub date", "pub_date"),
        ] if not meta.get(k)]
        if missing:
            st.warning(f"Missing info: {', '.join(missing)}")

        if result.get("verification"):
            with st.expander("✅ Fact-check results"):
                st.write(result["verification"]["flagged_claims"])

        with st.expander("🔧 Developer View"):
            t_meta, t_ent, t_tags = st.tabs(["Metadata", "Entities", "Tags"])
            with t_meta:
                st.json(result["metadata"])
            with t_ent:
                for ent in result.get("entities", []):
                    st.markdown(f"• **{ent['text']}** — {ent['label']}")
            with t_tags:
                for tag in result.get("tags", []):
                    st.markdown(f"• **{tag['tag_value']}** ({tag['tag_category']}) — {tag['confidence']:.2f}")

        if st.button("💾 Save to My Files", use_container_width=True, key="res_save"):
            content = f"Title: {meta.get('title', 'Untitled')}\n\nSummary:\n{result['summary']['content']}\n\nMetadata: {str(meta)}"
            db.insert_repository_item(
                title    = meta.get("title", "Untitled"),
                doc_type = "draft_paper" if result.get("doc_type") == "paper" else "case_note",
                content  = content,
            )
            st.success("Saved!")

    elif page == "history":
        st.markdown("## 🗂️ Research History")
        docs = db.fetch_all_documents()
        if not docs:
            st.info("No documents indexed yet.")
        else:
            for doc in docs:
                icon = "📄" if doc["doc_type"] == "paper" else "🏥"
                with st.expander(f"{icon} **{doc['title'] or 'Untitled'}** — {doc['ingested_at'][:10]}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"• Authors: {doc['authors'] or '—'}")
                        st.write(f"• Journal: {doc['journal'] or '—'}")
                        st.write(f"• DOI: {doc['doi'] or '—'}")
                    with col2:
                        summ = db.fetch_document_summary(doc["id"])
                        if summ:
                            st.write(summ["content"][:500] + "…")
                        tags = db.fetch_document_tags(doc["id"])
                        for t in tags[:5]:
                            st.markdown(
                                f"<span style='background:rgba(96,165,250,0.15);color:#60a5fa;"
                                f"padding:2px 8px;border-radius:6px;font-size:0.8rem;margin:2px'>"
                                f"{t['tag_value']}</span>",
                                unsafe_allow_html=True,
                            )

    elif page == "repository":
        st.markdown("## 📝 My Files")
        tab_create, tab_view = st.tabs(["➕ New Draft", "📂 My Drafts"])

        with tab_create:
            with st.form("res_new_draft"):
                draft_title   = st.text_input("Title", placeholder="e.g. Notes on diabetic foot ulcer")
                draft_type    = st.selectbox("Type", ["Case Note", "Draft Paper", "Patent Idea", "Personal"])
                draft_content = st.text_area("Content", height=250, placeholder="Write your notes here…")
                save_draft    = st.form_submit_button("💾 Save Draft", use_container_width=True)

            if save_draft and draft_title and draft_content:
                type_map = {"Case Note": "case_note", "Draft Paper": "draft_paper",
                            "Patent Idea": "patent_idea", "Personal": "personal"}
                db.insert_repository_item(draft_title, type_map[draft_type], draft_content)
                st.success("Saved!")
                st.rerun()

        with tab_view:
            items = db.fetch_repository_items(submitted_only=False)
            if not items:
                st.info("No drafts yet.")
            else:
                for item in items:
                    status = "✅ Submitted" if item["submitted"] else "📝 Draft"
                    with st.expander(f"{item['title']} — {status}"):
                        st.write(item["content"][:800] + "…")
                        if not item["submitted"]:
                            c_sub, c_del = st.columns(2)
                            with c_sub:
                                if st.button("📤 Submit", key=f"res_sub_{item['id']}", use_container_width=True):
                                    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode="w") as tmp:
                                        tmp.write(item["content"])
                                        tmp_path = tmp.name
                                    try:
                                        pipeline.ingest_document(tmp_path, doc_type="case")
                                        db.mark_repository_submitted(item["id"])
                                        st.success("Submitted!")
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"Failed: {e}")
                                    finally:
                                        os.remove(tmp_path)
                            with c_del:
                                if st.button("🗑️ Delete", key=f"res_del_{item['id']}", use_container_width=True):
                                    db.delete_repository_item(item["id"])
                                    st.rerun()
