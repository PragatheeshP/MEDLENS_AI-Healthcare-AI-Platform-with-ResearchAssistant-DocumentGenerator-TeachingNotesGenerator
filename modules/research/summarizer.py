"""
summarizer.py
-------------
Feature 4: Research Summaries.

Model choice and why, as of the Groq free tier in 2026:

  flash / standard -> llama-3.1-8b-instant
      [Likely] Free tier allows roughly 14,400 requests/day on this
      model specifically -- by far the most permissive model in
      Groq's free lineup, which is exactly why it should carry the
      bulk of your traffic (this mirrors the original blueprint's own
      "GPT-4o-mini for 70% of queries" cost-saving logic, just with a
      free model instead of a cheap one).

  detailed -> llama-3.3-70b-versatile
      [Likely] Higher quality, but the free tier caps this one much
      lower (~1,000 requests/day). Reserve it for the summary type
      that actually needs the extra reasoning quality -- don't default
      every call to the expensive-on-quota model "just in case."

Pull current numbers from https://console.groq.com/docs/rate-limits
before you rely on this for anything beyond a PoC -- free-tier limits
are the one thing in this stack that Groq can change without
notice, and a hardcoded assumption here is a PoC-killing surprise
three weeks from now.

Temperature is fixed at 0.1, matching the original blueprint's choice
-- this is a "summarize what's there" task, not a creative one, so the
low temperature isn't a stylistic preference, it's a hallucination
mitigation.
"""

import shared.config as config

_client = None


def _get_client():
    global _client
    if _client is None:
        if not config.GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Get a free key at "
                "https://console.groq.com and put it in a .env file "
                "next to this script: GROQ_API_KEY=gsk_..."
            )
        from groq import Groq
        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


SUMMARY_CONFIGS = {
    "flash": {
        "model": "llama-3.1-8b-instant",
        "max_tokens": 180,
        "instruction": "Write a 50-80 word flash summary: the single most important finding, nothing else.",
    },
    "standard": {
        "model": "llama-3.1-8b-instant",
        "max_tokens": 600,
        "instruction": (
            "Write a 250-400 word summary with these sections: Background, "
            "Methods, Key Findings, Limitations."
        ),
    },
    "detailed": {
        "model": "llama-3.3-70b-versatile",
        "max_tokens": 1400,
        "instruction": (
            "Write a 700-1000 word analytical brief with these sections: "
            "Background, Methodology, Results, Limitations, Implications "
            "for practice."
        ),
    },
}

SYSTEM_PROMPT = (
    "You are a medical research summarization assistant. Base every "
    "statement strictly on the SOURCE TEXT provided. If the source text "
    "does not contain enough information to address something, say so "
    "explicitly instead of inferring or inventing details. Never provide "
    "patient-specific treatment recommendations -- only summarize what "
    "the source document reports."
)


def generate_summary(source_text: str, summary_type: str = "standard") -> dict:
    if summary_type not in SUMMARY_CONFIGS:
        raise ValueError(f"Unknown summary_type '{summary_type}'. Choose from {list(SUMMARY_CONFIGS)}.")

    cfg = SUMMARY_CONFIGS[summary_type]
    client = _get_client()

    response = client.chat.completions.create(
        model=cfg["model"],
        max_tokens=cfg["max_tokens"],
        temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            # [:12000] chars is a crude context-budget guard, not real
            # token counting -- fine for a PoC, swap for a tokenizer-based
            # truncation (tiktoken or the model's own tokenizer) once you
            # care about exact context-window usage.
            {"role": "user", "content": f"{cfg['instruction']}\n\nSOURCE TEXT:\n{source_text[:12000]}"},
        ],
    )

    return {
        "summary_type": summary_type,
        "content": response.choices[0].message.content,
        "model_used": cfg["model"],
    }


def verify_summary(source_text: str, summary_content: str) -> dict:
    """
    Lightweight stand-in for the blueprint's "chain-of-verification"
    step: one extra LLM call that asks the model to point out any
    claim in the summary it can't directly trace back to the source.

    This is NOT the same guarantee as a real verification agent doing
    sentence-by-sentence grounding checks -- it's a single pass, prone
    to the same blind spots as the model that wrote the summary in the
    first place. Treat a "NO_UNSUPPORTED_CLAIMS" result as "nothing
    obviously wrong jumped out," not as a certified-accurate stamp.
    """
    client = _get_client()
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        max_tokens=300,
        temperature=0.0,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a strict fact-checker. Compare the SUMMARY against "
                    "the SOURCE. List any claim in the summary that is not "
                    "directly supported by the source. If every claim is "
                    "supported, reply with exactly: NO_UNSUPPORTED_CLAIMS"
                ),
            },
            {"role": "user", "content": f"SOURCE:\n{source_text[:8000]}\n\nSUMMARY:\n{summary_content}"},
        ],
    )
    return {"flagged_claims": response.choices[0].message.content}
