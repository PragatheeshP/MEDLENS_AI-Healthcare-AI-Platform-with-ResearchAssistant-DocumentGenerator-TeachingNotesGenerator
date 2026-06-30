"""
Swimlane 3: AI Core Engine
- LLM-Driven Dynamic Template Selector
- Clinical Context Builder
- Multimodal Analysis Engine (Groq Llama 3.2 Vision)
- Documentation Generator (Groq)
- Media Annotation Engine
"""

import os
import json
import base64
from typing import Dict, Any, List
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

import shared.config as config
from modules.clinical.templates import TEMPLATE_MAP, FALLBACK_TEMPLATE

import re
from datetime import datetime

# ==================== LLM INITIALIZATION ====================
groq_llm = ChatGroq(
    model=config.GROQ_TEXT_MODEL,
    api_key=config.GROQ_API_KEY,
    temperature=0.2,
    max_tokens=4096
)

groq_vision = ChatGroq(
    model=config.GROQ_VISION_MODEL,
    api_key=config.GROQ_API_KEY,
    temperature=0.1,
    max_tokens=2048
)

# ==================== HELPER FUNCTIONS ====================
def encode_image_to_base64(image_path: str) -> str:
    """Convert image file to base64 string for Groq vision API."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def analyze_image_with_groq(image_path: str, specialty: str, procedure: str) -> str:
    """Analyze a single image using Groq Llama 3.2 Vision."""
    try:
        base64_image = encode_image_to_base64(image_path)
        
        message = HumanMessage(
            content=[
                {
                    "type": "text",
                    "text": (
                        f"You are a medical imaging analyst specializing in {specialty}. "
                        f"Analyze this image from a {procedure} procedure. "
                        f"Describe: anatomical structures visible, surgical instruments, "
                        f"key findings, abnormalities, and clinical relevance. "
                        f"Be concise (under 100 words). Use medical terminology."
                    ),
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{base64_image}"
                    },
                },
            ]
        )
        
        response = groq_vision.invoke([message])
        return response.content
        
    except Exception as e:
        return f"Vision analysis error: {str(e)}"


# ==================== GRAPH NODES ====================
def select_template_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LLM-Driven Dynamic Template Selector.
    Uses Groq to verify specialty confidence and select appropriate template.
    """
    specialty = state["enriched_context"].get("specialty", "General Surgery")
    procedure_type = state["enriched_context"].get("procedure_type", "Unknown")
    
    prompt = f"""You are a medical procedure classifier.
Given:
- Declared Specialty: {specialty}
- Procedure Type: {procedure_type}

Respond ONLY in this JSON format (no markdown, no explanation):
{{"specialty": "<best matching specialty>", "confidence": 0.85, "reasoning": "<one sentence>"}}

Confidence must be 0.0 to 1.0. If the procedure type does not match the specialty well, confidence should be low.
"""
    
    response = groq_llm.invoke([
        SystemMessage(content="You are a precise medical classifier. Output valid JSON only. No markdown formatting."),
        HumanMessage(content=prompt)
    ])
    
    try:
        # Clean up potential markdown formatting
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        content = content.strip()
        
        result = json.loads(content)
        selected = result.get("specialty", specialty)
        confidence = float(result.get("confidence", 0.8))
    except Exception:
        # Fallback if LLM returns malformed JSON
        selected = specialty
        confidence = 0.8
    
    # Template confidence gate (< 0.6 triggers fallback)
    if confidence >= 0.6:
        template_prompt = TEMPLATE_MAP.get(selected, FALLBACK_TEMPLATE)
    else:
        template_prompt = FALLBACK_TEMPLATE
    
    return {
        **state,
        "selected_template": selected,
        "template_confidence": confidence,
        "template_prompt": template_prompt,
    }


def build_context_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Clinical Context Builder.
    Segments transcript into procedure phases and builds enriched context string.
    """
    transcript = state.get("transcript", {})
    segments = transcript.get("segments", [])
    
    phases = {
        "pre_operative": [],
        "intra_operative": [],
        "post_operative": []
    }
    
    # Keyword-based phase segmentation
    pre_keywords = ["prepared", "consent", "anesthesia", "positioned", "pre-op", "before", "prepping"]
    intra_keywords = ["incision", "operating", "procedure", "surgical", "removed", "repaired", "suture", "dissect", "clamp", "cauter"]
    post_keywords = ["completed", "closed", "post-op", "recovery", "instructions", "follow-up", "discharge", "dressing"]
    
    for seg in segments:
        text = seg.get("text", "").lower()
        if any(k in text for k in pre_keywords):
            phases["pre_operative"].append(seg)
        elif any(k in text for k in post_keywords):
            phases["post_operative"].append(seg)
        else:
            # Default to intra-operative if not clearly pre or post
            phases["intra_operative"].append(seg)
    
    # Fallback: if any phase is empty, distribute evenly
    if not any(phases.values()):
        third = len(segments) // 3
        phases["pre_operative"] = segments[:third]
        phases["intra_operative"] = segments[third:2*third]
        phases["post_operative"] = segments[2*third:]
    
    # Build the enriched context text block
    pre_text = " ".join([s.get("text", "") for s in phases["pre_operative"]])
    intra_text = " ".join([s.get("text", "") for s in phases["intra_operative"]])
    post_text = " ".join([s.get("text", "") for s in phases["post_operative"]])
    
    context_text = f"""PATIENT: {state["enriched_context"].get("patient_id", "N/A")}
DOCTOR: {state["enriched_context"].get("doctor_name", state["enriched_context"].get("doctor_id", "N/A"))} 
SPECIALTY: {state["selected_template"]}
PROCEDURE: {state["enriched_context"].get("procedure_type", "N/A")}
DEPARTMENT: {state["enriched_context"].get("department", "N/A")}

PRE-OPERATIVE PHASE:
{pre_text}

INTRA-OPERATIVE PHASE:
{intra_text}

POST-OPERATIVE PHASE:
{post_text}

MEDICAL HISTORY: {state["enriched_context"].get("medical_history", "None")}
ALLERGIES: {state["enriched_context"].get("allergies", "None")}
"""
    
    return {
        **state,
        "procedure_phases": phases,
        "context_text": context_text,
    }


def multimodal_analysis_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Multimodal Analysis Engine using Groq Llama 3.2 Vision.
    Analyzes preprocessed images/video frames and generates clinical insights.
    """
    media_frames = state.get("preprocessed_media", [])
    if not media_frames:
        return {**state, "visual_insights": []}
    
    insights = []
    specialty = state.get("selected_template", "General Surgery")
    procedure = state["enriched_context"].get("procedure_type", "procedure")
    
    # Limit to 5 frames to respect free tier rate limits
    frames_to_analyze = media_frames[:5]
    
    for frame in frames_to_analyze:
        insight_text = analyze_image_with_groq(
            frame["path"],
            specialty,
            procedure
        )
        
        insights.append({
            "frame_path": frame["path"],
            "timestamp": frame.get("timestamp", 0.0),
            "insight": insight_text
        })
    
    return {**state, "visual_insights": insights}

def sanitize_section_text(text: str, context: Dict[str, Any]) -> str:
    """
    Remove LLM-generated placeholders and replace with actual data.
    """
    if not text:
        return text
    
    # Get real values from context
    patient_id = context.get("patient_id", "N/A")
    doctor_name = context.get("doctor_name", context.get("doctor_id", "N/A"))
    now = datetime.now().strftime("%Y-%m-%d")
    
    # Common placeholder patterns to remove/replace
    replacements = [
        (r"Date:\s*\[Current Date\]", f"Date: {now}"),
        (r"Date:\s*\[Date\]", f"Date: {now}"),
        (r"Date:\s*\[Date of Consultation\]", f"Date: {now}"),
        (r"Patient ID:\s*\[Patient ID\]", f"Patient ID: {patient_id}"),
        (r"Patient ID:\s*\[Patient ID\]", f"Patient ID: {patient_id}"),
        (r"Consultant:\s*\[Consultant's Name\]", f"Consultant: {doctor_name}"),
        (r"Consultant:\s*\[Consultant Name\]", f"Consultant: {doctor_name}"),
        (r"Discharge Date:\s*\[Current Date\]", f"Discharge Date: {now}"),
        (r"Date:\s*\[Date of Procedure\]", f"Date: {now}"),
        (r"To:\s*\[Recipient\]", ""),
        (r"From:\s*\[Sender\]", ""),
        (r"Subject:\s*\[Subject\]", ""),
        (r"\[.*?\]", ""),  # Catch-all: remove any remaining bracketed placeholders
    ]
    
    for pattern, replacement in replacements:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    
    # Clean up double spaces and empty lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)
    text = text.strip()
    
    return text

def generate_documentation_node(state: Dict[str, Any]) -> Dict[str, Any]:
    template_prompt = state.get("template_prompt", FALLBACK_TEMPLATE)
    context_text = state.get("context_text", "")
    visual_insights = state.get("visual_insights", [])
    
    visual_text = "\n\nVISUAL FINDINGS:\n"
    if visual_insights:
        for v in visual_insights:
            visual_text += f"[Frame at {v['timestamp']}s]: {v['insight']}\n"
    else:
        visual_text += "No visual media available for this procedure.\n"
    
    # UPDATED SYSTEM PROMPT — explicitly forbids placeholders
    system_prompt = f"""{template_prompt}

You are generating clinical documentation. You MUST produce ALL of the following document types in order:
1. Operative Notes
2. Clinical Notes
3. Consultation Notes
4. Progress Notes
5. Discharge Summaries

CRITICAL RULES:
- Use the provided transcript and visual findings ONLY.
- Do NOT use placeholders like [Current Date], [Patient ID], [Consultant's Name], or [Date].
- If you do not know a specific date, name, or ID, OMIT the field entirely rather than using a placeholder.
- Use actual information from the context. If actual information is missing, simply write the narrative without that field.
- Be medically precise and thorough.
- Format each section with a clear header like "### Operative Notes".
- Do not skip any section. If information is limited, write "No specific information documented" rather than omitting it.
"""
    
    human_prompt = f"""PROCEDURE CONTEXT:
{context_text}
{visual_text}

Generate all 5 document types now with clear headers. Remember: NO placeholders like [Current Date] or [Patient ID]."""
    
    response = groq_llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_prompt)
    ])
    
    content = response.content
    
    # Parse sections from LLM output
    sections = {}
    current_section = None
    current_text = []
    
    for line in content.split("\n"):
        line_stripped = line.strip()
        
        detected_type = None
        for doc_type in config.DOCUMENT_TYPES:
            if doc_type.lower() in line_stripped.lower() and (
                line_stripped.startswith("#") or 
                line_stripped.startswith(doc_type) or
                line_stripped.endswith(":") or
                line_stripped.endswith(doc_type)
            ):
                detected_type = doc_type
                break
        
        if detected_type:
            if current_section and current_text:
                sections[current_section] = "\n".join(current_text).strip()
            current_section = detected_type
            current_text = []
        elif current_section:
            current_text.append(line)
    
    if current_section and current_text:
        sections[current_section] = "\n".join(current_text).strip()
    
    if not sections:
        sections = {"Clinical Notes": content}
    
    # ==================== SANITIZE ALL SECTIONS ====================
    context_for_sanitizer = {
        "patient_id": state["enriched_context"].get("patient_id"),
        "doctor_id": state["enriched_context"].get("doctor_id"),
        "doctor_name": state["enriched_context"].get("doctor_name", state["enriched_context"].get("doctor_id")),
    }
    
    for doc_type in list(sections.keys()):
        sections[doc_type] = sanitize_section_text(sections[doc_type], context_for_sanitizer)
    
    return {**state, "clinical_draft": sections}





def annotate_media_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Media Annotation Engine.
    Links visual insights to relevant document sections via keyword overlap.
    """
    sections = state.get("clinical_draft", {})
    visual_insights = state.get("visual_insights", [])
    
    annotated = {
        "sections": sections,
        "media_links": [],
        "procedure_metadata": state.get("enriched_context", {}),
        "draft_id": state.get("draft_id", "UNKNOWN"),
    }
    
    for v in visual_insights:
        linked = False
        v_insight_lower = v["insight"].lower()
        v_words = set(v_insight_lower.split())
        
        for section_name, section_text in sections.items():
            text_words = set(section_text.lower().split())
            # Overlap threshold: 3+ shared words
            if len(v_words & text_words) > 3:
                annotated["media_links"].append({
                    "section": section_name,
                    "frame_path": v["frame_path"],
                    "timestamp": v["timestamp"],
                    "insight": v["insight"]
                })
                linked = True
                break  # Link to first matching section only
        
        # Default link to Operative Notes if no match found
        if not linked:
            annotated["media_links"].append({
                "section": "Operative Notes",
                "frame_path": v["frame_path"],
                "timestamp": v["timestamp"],
                "insight": v["insight"]
            })
    
    return {**state, "annotated_draft": annotated}