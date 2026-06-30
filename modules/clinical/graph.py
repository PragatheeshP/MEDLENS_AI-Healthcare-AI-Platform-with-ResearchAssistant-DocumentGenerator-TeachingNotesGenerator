"""
modules/clinical/graph.py
LangGraph workflow for Clinical Documentation (Capability 2).
Rewritten from original graph.py to use unified module paths.
"""

from langgraph.graph import StateGraph, END
from modules.clinical.state import ClinicalDocState
from modules.clinical.nodes.ingestion import ingestion_node
from modules.clinical.nodes.ai_engine import (
    select_template_node,
    build_context_node,
    multimodal_analysis_node,
    generate_documentation_node,
    annotate_media_node,
)
from modules.clinical.nodes.review import review_gate_node, finalize_document_node
from modules.clinical.nodes.distribution import distribution_node


def create_workflow():
    workflow = StateGraph(ClinicalDocState)

    workflow.add_node("ingestion",             ingestion_node)
    workflow.add_node("select_template",       select_template_node)
    workflow.add_node("build_context",         build_context_node)
    workflow.add_node("multimodal_analysis",   multimodal_analysis_node)
    workflow.add_node("generate_documentation",generate_documentation_node)
    workflow.add_node("annotate_media",        annotate_media_node)
    workflow.add_node("review_gate",           review_gate_node)
    workflow.add_node("finalize_document",     finalize_document_node)
    workflow.add_node("distribution",          distribution_node)

    workflow.set_entry_point("ingestion")

    def route_ingestion(state):
        if state.get("error"):
            return END
        if not state.get("consent_verified"):
            return END
        return "select_template"

    workflow.add_conditional_edges(
        "ingestion",
        route_ingestion,
        {END: END, "select_template": "select_template"}
    )

    workflow.add_edge("select_template",        "build_context")
    workflow.add_edge("build_context",          "multimodal_analysis")
    workflow.add_edge("multimodal_analysis",    "generate_documentation")
    workflow.add_edge("generate_documentation", "annotate_media")
    workflow.add_edge("annotate_media",         "review_gate")

    def route_review(state):
        if state.get("error"):
            return END
        if state.get("doctor_approved") is True:
            return "finalize_document"
        return END

    workflow.add_conditional_edges(
        "review_gate",
        route_review,
        {END: END, "finalize_document": "finalize_document"}
    )

    workflow.add_edge("finalize_document", "distribution")
    workflow.add_edge("distribution",      END)

    return workflow.compile()


app_graph = create_workflow()
