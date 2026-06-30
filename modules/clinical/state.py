"""
LangGraph State Definition
Represents the complete data flow through all 5 swimlanes.
"""

from typing import TypedDict, List, Dict, Optional, Any
from datetime import datetime

class ClinicalDocState(TypedDict):
    # ==================== SWIMLANE 1: INPUTS (IF-01, IF-02, IF-03) ====================
    transcript: Dict[str, Any]          # IF-01: Structured transcript from Capability 1
    procedure_metadata: Dict[str, Any]  # IF-02: Patient/Doctor/Procedure data
    media_paths: List[str]             # IF-03: Image/video file paths
    
    # ==================== SWIMLANE 2: INGESTION & PRE-PROCESSING ====================
    consent_verified: bool
    validation_errors: List[str]
    preprocessed_media: List[Dict]     # Frames + metadata
    enriched_context: Dict[str, Any]   # EMR cross-reference + temporal alignment
    temporal_map: Dict[str, Any]     # Transcript timestamp -> video frame mapping
    
    # ==================== SWIMLANE 3: AI CORE ENGINE ====================
    selected_template: str
    template_confidence: float
    template_prompt: str
    procedure_phases: Dict[str, str]   # Pre-op / Intra-op / Post-op
    visual_insights: List[str]         # Output from Gemini vision model
    clinical_draft: Dict[str, str]     # Generated notes by type
    annotated_draft: Dict[str, Any]    # Text + linked media annotations
    
    # ==================== SWIMLANE 4: SYNCHRONOUS REVIEW ====================
    draft_id: str
    doctor_approved: Optional[bool]
    doctor_edits: Optional[str]
    version: int
    approval_timestamp: Optional[str]
    rejection_reason: Optional[str]
    
    # ==================== SWIMLANE 5: DISTRIBUTION ====================
    approved_document: Dict[str, Any]
    exports: Dict[str, str]           # pdf_path, word_path, excel_path
    downstream_status: Dict[str, Any] # IF-04, IF-05, IF-06 delivery status
    
    # Error handling
    error: Optional[str]