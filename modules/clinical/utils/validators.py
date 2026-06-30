"""
Input Validation & Consent Management
SOW Section 8: Compliance & Security
"""

from typing import List, Dict, Any
import re

def validate_transcript(transcript: Dict) -> List[str]:
    """Validate IF-01 structured transcript format."""
    errors = []
    required_keys = ["segments", "medical_terms", "speakers"]
    for key in required_keys:
        if key not in transcript:
            errors.append(f"Missing transcript key: {key}")
    return errors

def validate_metadata(metadata: Dict) -> List[str]:
    """Validate IF-02 procedure metadata."""
    errors = []
    required = ["patient_id", "doctor_id", "specialty", "procedure_type", "department"]
    for key in required:
        if key not in metadata or not metadata[key]:
            errors.append(f"Missing metadata: {key}")
    
    if metadata.get("specialty") not in [
        "Dentistry", "ENT", "Ophthalmology", 
        "Dermatology", "Plastic Surgery", "General Surgery"
    ]:
        errors.append(f"Invalid specialty: {metadata.get('specialty')}")
    
    return errors

def validate_media(media_paths: List[str]) -> List[str]:
    """Validate IF-03 media paths."""
    errors = []
    valid_extensions = (".jpg", ".jpeg", ".png", ".mp4", ".mov", ".avi")
    for path in media_paths:
        if not path.lower().endswith(valid_extensions):
            errors.append(f"Invalid media format: {path}")
    return errors

def verify_consent(metadata: Dict) -> bool:
    """
    SOW Section 8: Consent Management Gate
    Checks if patient consent is recorded in metadata.
    """
    consent_flags = metadata.get("consent", {})
    return (
        consent_flags.get("patient_consent") is True and
        consent_flags.get("data_processing_consent") is True and
        consent_flags.get("ai_documentation_consent") is True
    )