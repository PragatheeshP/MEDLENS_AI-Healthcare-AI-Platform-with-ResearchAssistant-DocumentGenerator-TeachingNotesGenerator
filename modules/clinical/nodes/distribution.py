"""
Swimlane 5: Distribution & Downstream
- Parallel Export Engine (PDF/Word/Excel)
- Downstream Interface Delivery (IF-04, IF-05, IF-06)
"""

from typing import Dict, Any
from modules.clinical.utils.exporters import export_all_formats

def distribution_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parallel Export & Downstream Distribution.
    """
    if not state.get("approved_document"):
        return {**state, "error": "No approved document to distribute"}
    
    # 1. Parallel Export to all 3 formats
    exports = export_all_formats(state["approved_document"])
    
    # 2. Mock Downstream Delivery
    downstream = {
        "if_04_capability_3": {
            "status": "queued",
            "payload": {
                "procedure_summary": state["approved_document"]["sections"].get("Operative Notes", ""),
                "media_links": state["approved_document"]["media_links"],
                "specialty": state["approved_document"]["specialty"],
            }
        },
        "if_05_capability_4": {
            "status": "queued",
            "payload": {
                "clinical_note": state["approved_document"]["sections"].get("Clinical Notes", ""),
                "metadata": {
                    "patient_id": state["approved_document"]["patient_id"],
                    "specialty": state["approved_document"]["specialty"],
                    "procedure_type": state["approved_document"]["procedure_type"],
                    "anonymized": True,
                }
            }
        },
        "if_06_emr_ehr": {
            "status": "queued",
            "payload": {
                "hl7_fhir_bundle": {
                    "resourceType": "Bundle",
                    "type": "document",
                    "patient_id": state["approved_document"]["patient_id"],
                    "composition": state["approved_document"]["sections"]
                }
            }
        }
    }
    
    return {
        **state,
        "exports": exports,
        "downstream_status": downstream,
    }