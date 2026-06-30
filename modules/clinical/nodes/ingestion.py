"""
Swimlane 2: Ingestion & Pre-Processing
- Consent verification
- Data validation
- Media preprocessing
- Context enrichment
- Temporal alignment
"""

import uuid
from typing import Dict, Any
from modules.clinical.utils.validators import validate_transcript, validate_metadata, validate_media, verify_consent
from modules.clinical.utils.media_processor import preprocess_media, align_temporal

def ingestion_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Master ingestion node that orchestrates all pre-processing.
    """
    # Initialize error tracking
    all_errors = []
    
    # 1. Validate all inputs (IF-01, IF-02, IF-03)
    transcript_errors = validate_transcript(state.get("transcript", {}))
    meta_errors = validate_metadata(state.get("procedure_metadata", {}))
    media_errors = validate_media(state.get("media_paths", []))
    
    all_errors.extend(transcript_errors + meta_errors + media_errors)
    
    if all_errors:
        return {
            **state,
            "validation_errors": all_errors,
            "error": f"Validation failed: {'; '.join(all_errors)}"
        }
    
    # 2. Consent Verification Gate (SOW Section 8)
    consent_ok = verify_consent(state["procedure_metadata"])
    if not consent_ok:
        return {
            **state,
            "consent_verified": False,
            "error": "Consent verification failed. Patient consent or AI processing consent missing."
        }
    
    # 3. Media Preprocessing
    media_frames = preprocess_media(state["media_paths"])
    
    # 4. Context Enrichment (Mock EMR/HIS cross-reference for prototype)
    enriched = {
        "patient_id": state["procedure_metadata"]["patient_id"],
        "doctor_id": state["procedure_metadata"]["doctor_id"],
        "doctor_name": state["procedure_metadata"].get("doctor_name", "Unknown"),
        "specialty": state["procedure_metadata"]["specialty"],
        "procedure_type": state["procedure_metadata"]["procedure_type"],
        "department": state["procedure_metadata"]["department"],
        "emr_verified": True,  # Mock: EMR lookup successful
        "previous_procedures": [],  # Mock: Would fetch from EMR
        "allergies": state["procedure_metadata"].get("allergies", []),
        "medical_history": state["procedure_metadata"].get("medical_history", []),
    }
    
    # 5. Temporal Alignment
    segments = state["transcript"].get("segments", [])
    temporal_map = align_temporal(segments, media_frames)
    
    return {
        **state,
        "consent_verified": True,
        "validation_errors": [],
        "preprocessed_media": media_frames,
        "enriched_context": enriched,
        "temporal_map": temporal_map,
        "draft_id": str(uuid.uuid4())[:8].upper(),
    }