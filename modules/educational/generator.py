"""
MEDLENS — AI Capability 3: Educational Content Generator
Input  : Procedure transcript / description
Outputs: 1. Procedure Summary
          2. Teaching Notes
          3. Presentation Content
          4. Learning Module Draft
"""

from modules.educational.sarvam_client import call_sarvam

BASE_SYSTEM = """You are MEDLENS, an expert AI medical education assistant for the MEDLENS 
Healthcare Platform. You generate structured, accurate clinical educational content 
from procedure recordings and transcripts. Always use proper medical terminology. 
Format your output clearly with headings and bullet points. 
Respond in the same language the user writes in (Tamil, Hindi, or English)."""


SUMMARY_SYSTEM = BASE_SYSTEM + """
Your task: Generate a concise PROCEDURE SUMMARY (max 250 words).
Structure it as:
## Procedure Summary
**Procedure Name:** ...
**Specialty:** ...
**Objective:** ...
**Key Steps:** (numbered list)
**Outcome:** ...
**Clinical Significance:** ...
"""

def generate_procedure_summary(transcript: str) -> str:
    return call_sarvam(SUMMARY_SYSTEM,
        f"Generate a procedure summary from this clinical transcript:\n\n{transcript}")


TEACHING_SYSTEM = BASE_SYSTEM + """
Your task: Generate detailed TEACHING NOTES for medical students.
Structure:
## Teaching Notes
### Learning Objectives (3-5 bullet points)
### Anatomy & Background
### Step-by-Step Procedure Breakdown (numbered, detailed)
### Common Mistakes to Avoid
### Key Takeaways
### Assessment Questions (3 MCQs with answers)
"""

def generate_teaching_notes(transcript: str) -> str:
    return call_sarvam(TEACHING_SYSTEM,
        f"Generate teaching notes for medical students from:\n\n{transcript}")


PRESENTATION_SYSTEM = BASE_SYSTEM + """
Your task: Generate PRESENTATION SLIDE CONTENT (ready for PowerPoint).
Structure exactly as:
## Presentation Content

### Slide 1: Title
[Procedure name + specialty + date placeholder]

### Slide 2: Learning Objectives
[3-4 bullet points]

### Slide 3: Background & Anatomy
[4-5 bullet points]

### Slide 4: Indications & Contraindications
[Two columns: Indications | Contraindications]

### Slide 5: Step-by-Step Procedure
[Numbered steps, one per bullet]

### Slide 6: Instruments & Equipment
[Bullet list]

### Slide 7: Complications & Management
[Table format: Complication | Prevention | Management]

### Slide 8: Key Takeaways
[3-4 bullet points]

### Slide 9: References
[Placeholder references]
"""

def generate_presentation_content(transcript: str) -> str:
    return call_sarvam(PRESENTATION_SYSTEM,
        f"Generate presentation slide content from:\n\n{transcript}")


MODULE_SYSTEM = BASE_SYSTEM + """
Your task: Generate a complete LEARNING MODULE DRAFT (SCORM-ready structure).
Structure:
## Learning Module Draft

### Module Title & Code
### Target Audience
### Prerequisites
### Duration Estimate
### Module Overview (2-3 sentences)
### Unit 1: Introduction
  - Content summary
  - Key concepts
### Unit 2: Core Procedure
  - Content summary  
  - Practical steps
### Unit 3: Clinical Application
  - Case scenarios
  - Decision points
### Assessment Plan
  - Pre-test topics (3 questions)
  - Post-test topics (3 questions)
  - Practical evaluation criteria
### Difficulty Tags
  [Beginner / Intermediate / Advanced]
### Suggested Video Timestamps
  [Intro: 0:00 | Anatomy: 2:30 | Procedure: 5:00 | Summary: 18:00]
"""

def generate_learning_module(transcript: str) -> str:
    return call_sarvam(MODULE_SYSTEM,
        f"Generate a learning module draft from:\n\n{transcript}")


CHAT_SYSTEM = BASE_SYSTEM + """
You are now in chat mode. The user has already generated educational content from 
a procedure transcript. Answer their follow-up questions helpfully and accurately.
Keep responses concise (under 200 words) unless asked to elaborate.
"""

def chat_followup(messages: list) -> str:
    """messages = [{"role":..., "content":...}, ...]  (full history)"""
    from modules.educational.sarvam_client import call_sarvam
    history_text = "\n".join(
        f"[{m['role'].upper()}]: {m['content']}" for m in messages[:-1]
    )
    last_user = messages[-1]["content"]
    combined = f"Conversation so far:\n{history_text}\n\nNew question: {last_user}"
    return call_sarvam(CHAT_SYSTEM, combined, temperature=0.6)
