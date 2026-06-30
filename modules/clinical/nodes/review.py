"""
Swimlane 4: Synchronous Review & Approval
- Doctor Review Queue (blocking)
- Manual Editing Interface
- Version Control
- Approval Workflow
"""

from datetime import datetime
from typing import Dict, Any

def review_gate_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Review Gate: Checks if doctor has approved.
    This node is designed to work with Streamlit's human-in-the-loop.
    If not approved, the graph pauses here.
    """
    # If already approved (e.g., from a previous run), pass through
    if state.get("doctor_approved") is True:
        return {
            **state,
            "approval_timestamp": state.get("approval_timestamp") or datetime.now().isoformat(),
        }
    
    # If rejected, capture reason
    if state.get("doctor_approved") is False:
        return {
            **state,
            "error": f"Rejected by doctor: {state.get('rejection_reason', 'No reason provided')}"
        }
    
    # If not yet reviewed, we return the state as-is
    # The Streamlit UI will handle the review and re-invoke
    return state

def finalize_document_node(state: Dict[str, Any]) -> Dict[str, Any]:
    if not state.get("doctor_approved"):
        return {**state, "error": "Cannot finalize: document not approved"}
    
    sections = state["annotated_draft"]["sections"].copy()
    if state.get("doctor_edits"):
        sections["Doctor Addendum"] = state["doctor_edits"]
    
    now = datetime.now().isoformat()
    
    approved_doc = {
        "patient_id": state["enriched_context"]["patient_id"],
        "doctor_id": state["enriched_context"]["doctor_id"],
        "doctor_name": state["enriched_context"].get("doctor_name", state["enriched_context"]["doctor_id"]),
        "specialty": state["selected_template"],
        "procedure_type": state["enriched_context"]["procedure_type"],
        "version": state.get("version", 1),
        "timestamp": now,
        "sections": sections,
        "media_links": state["annotated_draft"]["media_links"],
        "doctor_approved": True,
        "approval_timestamp": state.get("approval_timestamp") or now,  # <-- ensure it exists
        "ai_draft_id": state["draft_id"],
        "template_confidence": state["template_confidence"],
    }
    
    return {
        **state,
        "approved_document": approved_doc,
    }