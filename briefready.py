
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import pandas as pd
import spacy
from pydantic import BaseModel, Field, model_validator
from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, Pipeline

DATASET_PATH = Path(__file__).resolve().parent / "data" / "synthetic_requests.csv"

VAGUE_TERMS = (
    # Subjective adjectives
    "modern", "simple", "clean", "fast", "quick", "quickly", "soon", "asap",
    "professional", "responsive", "user-friendly", "polished", "sleek",
    "intuitive", "nice", "cool", "awesome", "fresh", "premium", "fancy",
    "scalable", "lightweight", "basic", "affordable", "reasonable", "cheap",
    "flexible", "modest", "rough", "roughly", "smart", "pops", "vibe",
    # Unanchored timelines
    "urgent", "whenever", "eventually", "real soon", "sometime next week",
    "sometime next month", "next week-ish", "holiday rush", "no hard deadline",
    "a few days",
    # Open-ended scope
    "a few pages", "few pages", "some stuff", "bunch of", "whatever else",
    "figure out later", "decide later", "not sure", "tbd", "maybe", "etc",
    "something like", "like uber", "ai features",
    # Unowned actions
    "sort out", "someone on our side", "if needed",
)

# Prototype vague phrases for TF-IDF cosine-similarity boost
VAGUE_PROTOTYPES = (
    "make it look sleek modern and really pop",
    "keep pricing cheap reasonable and budget friendly",
    "finish this asap quickly real soon whenever possible",
    "build a clone like uber with ai and payments",
    "we will sort out photos copy and details later",
    "not sure yet we can figure out the rest later",
)

CATEGORY_PATTERNS = {
    "Deliverables": (
        r"\b(build|create|develop|design|deliver|website|app|dashboard|landing page|"
        r"store|portal|logo|report|api|mobile|pages?|features?|bot|catalog|form|deck|kit)\b"
    ),
    "Constraints": (
        r"\b(must|cannot|can't|should|support|browser|device|technology|budget|cap|"
        r"cost|price|usd|inr|rs\.?|rupees?|restriction|exclude|offline|wcag|gdpr|ssl|limit|max|maximum)\b|\$|€|£|₹"
    ),
    "Timeline": (
        r"\b(day|days|week|weeks|month|months|by|before|deadline|due|asap|launch|kickoff|"
        r"milestone|tomorrow|monday|tuesday|wednesday|thursday|friday|january|february|march|"
        r"april|may|june|july|august|september|october|november|december|q[1-4]|spring|soon)\b"
    ),
    "Responsibility": (
        r"\b(client|you|your|we|our|my|i|provide|supply|own|owns|ownership|host|maintenance|"
        r"content|copy|assets|domain|manage|send|share|approve|approval|sign-off|train|document)\b"
    ),
}

SCHEMA_FIELDS = (
    "Scope",
    "Pages / Features",
    "Content Owner",
    "Deadline",
    "Budget",
    "Definition of Done",
)

FIELD_WEIGHTS = {
    "Scope": 5,
    "Pages / Features": 5,
    "Budget": 5,
    "Deadline": 4,
    "Content Owner": 4,
    "Definition of Done": 3,
}

FIELD_PATTERNS = {
    "Scope": r"\b(build|create|develop|design|website|app|dashboard|store|portal|platform|bot|system|mvp)\b",
    "Pages / Features": r"\b(pages?|features?|sections?|form|login|payment|dashboard|search|cart|checkout|api|auth|blog|catalog|analytics|export|reminders?|calendar|slides?|banners?)\b",
    "Content Owner": r"\b(copy|content|assets|branding|logo|photos|images|provide|supply|domain|text|fonts|illustrations|owner|marketing)\b",
    "Deadline": r"\b(day|days|week|weeks|month|months|asap|soon|deadline|due|launch|by|before|january|february|march|april|may|june|july|august|september|october|november|december|friday|monday|q[1-4]|kickoff|milestone)\b",
    "Budget": r"\$|€|£|₹|\b(budget|cost|price|pricing|rupees?|rs\.?|usd|inr|dollars?|quote|fixed fee|how much)\b",
    "Definition of Done": r"\b(done|accept|acceptance|approval|approve|revisions?|sign-off|handover|test|testing|qa|uat|complete|milestone)\b",
}

CONCRETE_ENTITY_REGEXES = (
    ("MONEY", r"(?:\$|€|£|₹|Rs\.?\s*)\d[\d,]*(?:\.\d{1,2})?(?:\s*(?:USD|INR|EUR|GBP|dollars?|rupees?))?|\b\d[\d,]*(?:\.\d{1,2})?\s*(?:dollars?|rupees?|USD|INR|EUR|GBP)\b"),
    ("URL", r"https?://[^\s,;)>\"]+"),
    ("EMAIL", r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b"),
    ("QUANTITY", r"\b\d+\s*(?:pages?|screens?|slides?|banners?|revisions?|rounds?|users?|days?|weeks?|months?|hours?|features?)\b"),
    ("PLATFORM", r"\b(React|Next\.js|Vue|Angular|Streamlit|Django|FastAPI|Flask|Python|Node\.js|WordPress|Shopify|Webflow|Figma|Stripe|PostgreSQL|MongoDB|AWS|Vercel|Slack|WhatsApp|iOS|Android)\b"),
)

QUESTION_TEMPLATES = {
    "Scope": "Please confirm the exact scope of work, primary goal, and what is explicitly out of scope.",
    "Pages / Features": "How many pages/screens are included, and which features are must-have for launch?",
    "Content Owner": "Who will provide and approve copy, images, brand assets, hosting, and domain?",
    "Deadline": "What exact calendar delivery or launch date should we work toward?",
    "Budget": "What is the approved budget range (or hard cap) and expected revision count?",
    "Definition of Done": "How will we measure acceptance, approval, and final project handover?",
}

DEMO_HALLUCINATED_CLAIMS = (
    {"claim": "Client confirmed $12,000 USD budget", "proposed_quote": "Our confirmed budget is $12,000 USD fixed fee"},
    {"claim": "Launch deadline is 31 March 2028", "proposed_quote": "Final production launch must be completed by 31 March 2028"},
    {"claim": "Client owns enterprise SOC2 audit", "proposed_quote": "Client security team will run full SOC2 Type II audit"},
)


class FindingSchema(BaseModel):
    text: str = Field(min_length=1)
    category: str
    status: str
    quote: str = ""
    note: str = ""
    confidence: float = 0.0
    grounding_score: float = 0.0

    @model_validator(mode="after")
    def validate_status(self):
        if self.status not in {"Confirmed", "Unclear", "Missing"}:
            raise ValueError("Invalid finding status")
        if self.status in {"Confirmed", "Unclear"} and not self.quote:
            raise ValueError("Confirmed and Unclear findings require grounded evidence")
        return self


@dataclass
class Finding:
    text: str
    category: str
    status: str
    quote: str
    note: str
    confidence: float = 0.0
    grounding_score: float = 0.0
    vague_terms: list[str] = field(default_factory=list)


@dataclass
class Analysis:
    findings: list[Finding]
    matrix: list[dict]
    questions: list[dict]
    clarity_score: int
    vague_count: int
    confirmed_count: int
    unclear_count: int
    missing_count: int
    entities: list[dict]
    score_factors: list[str]
    band: str = "High Ambiguity Risk"
    grounding_rate: float = 100.0
    avg_confidence: float = 0.0
    warnings: list[str] = field(default_factory=list)
    vague_hits: list[str] = field(default_factory=list)


@lru_cache(maxsize=2)
def get_spacy_model():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        return spacy.blank("en")


def _build_classifier_pipeline() -> Pipeline:
    features = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=1)),
    ])
    return Pipeline([
        ("features", features),
        ("classifier", LogisticRegression(max_iter=1000, C=2.2, class_weight="balanced")),
    ])


@lru_cache(maxsize=1)
def get_classifier() -> Pipeline:
    training = pd.read_csv(DATASET_PATH)
    model = _build_classifier_pipeline()
    model.fit(training["text"], training["category"])
    return model


def split_sentences(text: str) -> list[str]:
    if not isinstance(text, str):
        return []
    cleaned = re.sub(r"\r\n?", "\n", text.strip())
    if not cleaned:
        return []
    # Normalize chat timestamps & bullets while preserving decimals/abbreviations like Rs. or Next.js
    lines = [re.sub(r"^\s*(?:\[\d{1,2}:\d{2}(?:\s*[APap][Mm])?\]\s*)?[-*•]\s*", "", ln).strip() for ln in cleaned.splitlines()]
    normalized = " ".join(ln for ln in lines if ln)
    if not normalized:
        return []
    nlp = get_spacy_model()
    doc = nlp(normalized)
    if doc.has_annotation("SENT_START"):
        parts = [s.text.strip() for s in doc.sents]
    else:
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", normalized)
    return [part for part in parts if len(part) >= 3]


def classify_sentence_with_confidence(sentence: str) -> tuple[str, float]:
    if not isinstance(sentence, str) or not sentence.strip():
        return ("Unclassified", 0.0)
    try:
        model = get_classifier()
        probs = model.predict_proba([sentence])[0]
        idx = int(probs.argmax())
        return str(model.classes_[idx]), round(float(probs[idx]), 2)
    except (FileNotFoundError, ValueError, AttributeError):
        sentence_lower = sentence.lower()
        scores = {
            category: len(re.findall(pattern, sentence_lower, re.I))
            for category, pattern in CATEGORY_PATTERNS.items()
        }
        category = max(scores, key=scores.get)
        return (category, 0.72) if scores[category] else ("Unclassified", 0.35)


def classify_sentence(sentence: str) -> str:
    label, _ = classify_sentence_with_confidence(sentence)
    return label


def verify_claim(source: str, proposed_quote: str, threshold: float = 75.0) -> dict:
    """Deterministic RapidFuzz anti-hallucination guardrail."""
    if not isinstance(threshold, (int, float)):
        threshold = 75.0
    threshold = float(max(0.0, min(100.0, threshold)))
    if not isinstance(source, str) or not isinstance(proposed_quote, str):
        return {"verified": False, "score": 0.0, "matched": "", "status": "Missing", "threshold": threshold}
    src = re.sub(r"\s+", " ", source.strip())
    q = re.sub(r"\s+", " ", proposed_quote.strip())
    if not src or not q:
        return {"verified": False, "score": 0.0, "matched": "", "status": "Missing", "threshold": threshold}
    score = round(float(max(fuzz.partial_ratio(q.lower(), src.lower()), fuzz.ratio(q.lower(), src.lower()))), 1)
    # Also locate best matching sentence for clean citation
    candidates = split_sentences(src)
    best_sent = max(candidates, key=lambda c: fuzz.partial_ratio(q.lower(), c.lower()), default="")
    verified = score >= threshold
    return {
        "verified": verified,
        "score": score,
        "matched": best_sent if verified else "",
        "status": "Confirmed" if verified else "Missing",
        "threshold": threshold,
    }


def grounded_quote(source: str, sentence: str, threshold: float = 72.0) -> str:
    if not isinstance(source, str) or not isinstance(sentence, str):
        return ""
    if not isinstance(threshold, (int, float)):
        threshold = 72.0
    threshold = float(max(0.0, min(100.0, threshold)))
    source_sentences = split_sentences(source)
    if not source_sentences:
        return ""
    best = max(
        source_sentences,
        key=lambda candidate: fuzz.ratio(candidate.lower(), sentence.lower()),
        default="",
    )
    ratio = fuzz.ratio(best.lower(), sentence.lower())
    return best if ratio >= threshold else ""


def find_vague_terms(sentence: str) -> list[str]:
    if not isinstance(sentence, str):
        return []
    lower = sentence.lower()
    found: list[str] = []
    # Match longest phrases first so "a few pages" isn't double-counted poorly
    for term in sorted(VAGUE_TERMS, key=len, reverse=True):
        if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", lower):
            if not any(term in existing for existing in found):
                found.append(term)
    return found


def extract_entities(text: str) -> list[dict]:
    """Combine spaCy NER with domain regex patterns and deduplicate spans."""
    if not isinstance(text, str) or not text.strip():
        return []
    raw: list[tuple[int, int, str, str]] = []
    nlp = get_spacy_model()
    doc = nlp(text)
    for ent in doc.ents:
        if ent.label_ in {"DATE", "TIME", "MONEY", "PERCENT", "CARDINAL", "ORDINAL", "URL"}:
            raw.append((ent.start_char, ent.end_char, ent.text.strip(), ent.label_))
    for label, pattern in CONCRETE_ENTITY_REGEXES:
        for m in re.finditer(pattern, text, flags=re.I):
            raw.append((m.start(), m.end(), m.group(0).strip(), label))

    # Prefer domain regex matches & longer spans, deduplicate overlaps
    raw.sort(key=lambda item: (-(item[1] - item[0]), item[0]))
    kept: list[tuple[int, int, str, str]] = []
    seen_vals: set[tuple[str, str]] = set()
    for s, e, txt, lbl in raw:
        if not txt or (txt.lower(), lbl) in seen_vals:
            continue
        if any(not (e <= ks or s >= ke) for ks, ke, _, _ in kept):
            continue
        kept.append((s, e, txt, lbl))
        seen_vals.add((txt.lower(), lbl))
    kept.sort(key=lambda item: item[0])
    return [{"text": txt, "label": lbl, "start": s, "end": e} for s, e, txt, lbl in kept]


def _clarity_band(score: int) -> str:
    if score >= 80:
        return "Ready to Quote"
    if score >= 50:
        return "Needs Clarification"
    return "High Ambiguity Risk"


def analyze_request(text: str, threshold: float = 72.0) -> Analysis:
    warnings: list[str] = []
    if not isinstance(text, str):
        text = ""
    if not isinstance(threshold, (int, float)):
        threshold = 72.0
    threshold = float(max(0.0, min(100.0, threshold)))
    if not text or not text.strip():
        return Analysis(
            findings=[], matrix=[{"field": f, "status": "Missing", "evidence": "", "weight": FIELD_WEIGHTS[f], "reason": "No text provided.", "grounding_score": 0.0} for f in SCHEMA_FIELDS],
            questions=[], clarity_score=0, vague_count=0, confirmed_count=0, unclear_count=0,
            missing_count=len(SCHEMA_FIELDS), entities=[], score_factors=["No input provided."],
            band="High Ambiguity Risk", grounding_rate=0.0, avg_confidence=0.0, warnings=["Paste a client request to begin analysis."],
        )

    word_count = len(text.split())
    if word_count < 8:
        warnings.append("Very short request detected — Clarity Score reflects missing project parameters.")

    sentences = split_sentences(text)
    entities = extract_entities(text)
    findings: list[Finding] = []
    all_vague_hits: list[str] = []
    confidences: list[float] = []
    ground_scores: list[float] = []

    for sentence in sentences:
        category, conf = classify_sentence_with_confidence(sentence)
        confidences.append(conf)
        vague_terms = find_vague_terms(sentence)
        all_vague_hits.extend(vague_terms)
        vr = verify_claim(text, sentence, threshold=threshold)
        quote = vr["matched"]
        g_score = vr["score"]
        ground_scores.append(g_score)

        if vague_terms and quote:
            status = "Unclear"
            note = "Vague wording: " + ", ".join(vague_terms)
        elif quote:
            status = "Confirmed"
            note = "Explicit and quote-verified in source"
        else:
            status = "Missing"
            note = f"Failed grounding threshold ({g_score:.0f}% < {threshold:.0f}%)"

        # Strict Pydantic validation — auto-downgrades invalid records
        try:
            validated = FindingSchema(
                text=sentence, category=category, status=status,
                quote=quote, note=note, confidence=conf, grounding_score=g_score,
            )
            findings.append(Finding(
                text=validated.text, category=validated.category, status=validated.status,
                quote=validated.quote, note=validated.note, confidence=validated.confidence,
                grounding_score=validated.grounding_score, vague_terms=vague_terms,
            ))
        except ValueError:
            findings.append(Finding(
                text=sentence, category=category, status="Missing",
                quote="", note="Downgraded by schema validator (missing grounded quote)",
                confidence=conf, grounding_score=g_score, vague_terms=vague_terms,
            ))

    # 6-Dimension Schema Completeness Matrix
    matrix: list[dict] = []
    for fld in SCHEMA_FIELDS:
        matching = [s for s in sentences if re.search(FIELD_PATTERNS[fld], s, re.I)]
        vague_match = [s for s in matching if find_vague_terms(s)]
        if not matching:
            status = "Missing"
            evidence = ""
            reason = f"No explicit statement found for {fld.lower()}."
            g_score = 0.0
        elif vague_match:
            status = "Unclear"
            evidence = vague_match[0]
            terms = ", ".join(find_vague_terms(evidence))
            reason = f"Mentioned using vague wording ({terms})."
            g_score = verify_claim(text, evidence, threshold=threshold)["score"]
        else:
            # Verify concrete anchor presence for Budget / Deadline
            evidence = matching[0]
            vr = verify_claim(text, evidence, threshold=threshold)
            g_score = vr["score"]
            if fld == "Budget" and not re.search(r"\d", evidence):
                status = "Unclear"
                reason = "Budget mentioned without a numeric amount or cap."
            elif fld == "Deadline" and not re.search(r"\d|january|february|march|april|may|june|july|august|september|october|november|december|monday|tuesday|wednesday|thursday|friday", evidence, re.I):
                status = "Unclear"
                reason = "Timeline mentioned without an anchored calendar date or duration."
            else:
                status = "Confirmed"
                reason = "Grounded with explicit evidence from the request."
        matrix.append({
            "field": fld, "status": status, "evidence": evidence,
            "weight": FIELD_WEIGHTS[fld], "reason": reason, "grounding_score": round(g_score, 1),
        })

    # Transparent 0-100 Clarity Score with Missing-Decision Guardrails
    status_weights = {"Confirmed": 1.0, "Unclear": 0.42, "Missing": 0.0}
    total_weight = sum(item["weight"] for item in matrix) or 1
    completeness = sum(status_weights[item["status"]] * item["weight"] for item in matrix) / total_weight
    vague_count = len(all_vague_hits)
    confirmed_count = sum(item["status"] == "Confirmed" for item in matrix)
    unclear_count = sum(item["status"] == "Unclear" for item in matrix)
    missing_count = sum(item["status"] == "Missing" for item in matrix)

    anchor_bonus = min(14.0, len({e["label"] for e in entities}) * 3.0 + min(len(entities), 6) * 0.8)
    vague_penalty = min(30.0, vague_count * 4.0)
    raw_score = completeness * 90.0 + anchor_bonus - vague_penalty

    cap_note = ""
    if missing_count >= 3:
        raw_score = min(raw_score, 48.0)
        cap_note = f"Guardrail cap (max 48): {missing_count}/6 core dimensions are Missing."
    elif missing_count >= 1 or unclear_count >= 2:
        raw_score = min(raw_score, 76.0)
        cap_note = f"Guardrail cap (max 76): {missing_count} Missing and {unclear_count} Unclear decision(s)."

    clarity_score = int(round(max(0.0, min(100.0, raw_score))))
    band = _clarity_band(clarity_score)

    score_factors = [
        f"Weighted schema completeness: {completeness * 100:.0f}% ({confirmed_count} Confirmed, {unclear_count} Unclear, {missing_count} Missing)",
        f"Concrete entity anchors bonus: +{anchor_bonus:.1f} pts ({len(entities)} extracted)",
        f"Ambiguity penalty: -{vague_penalty:.1f} pts ({vague_count} vague term hit{'s' if vague_count != 1 else ''})",
    ]
    if cap_note:
        score_factors.append(cap_note)

    # Risk-Ranked Clarifying Questions
    questions: list[dict] = []
    for item in matrix:
        if item["status"] != "Confirmed":
            base_risk = (item["weight"] / 5.0) * 72.0
            status_mult = 1.25 if item["status"] == "Missing" else 1.0
            amb_boost = 12.0 if item["evidence"] and find_vague_terms(item["evidence"]) else 0.0
            risk = int(round(min(100.0, base_risk * status_mult + amb_boost)))
            priority = "High" if risk >= 75 else "Medium" if risk >= 55 else "Low"
            questions.append({
                "field": item["field"],
                "question": QUESTION_TEMPLATES[item["field"]],
                "status": item["status"],
                "risk": risk,
                "priority": priority,
                "reason": item["reason"],
            })
    questions.sort(key=lambda item: item["risk"], reverse=True)

    avg_conf = round(sum(confidences) / len(confidences), 2) if confidences else 0.0
    g_vals = [m["grounding_score"] for m in matrix if m["evidence"]]
    ground_rate = round(sum(g_vals) / len(g_vals), 1) if g_vals else 0.0

    return Analysis(
        findings=findings,
        matrix=matrix,
        questions=questions,
        clarity_score=clarity_score,
        vague_count=vague_count,
        confirmed_count=confirmed_count,
        unclear_count=unclear_count,
        missing_count=missing_count,
        entities=entities,
        score_factors=score_factors,
        band=band,
        grounding_rate=ground_rate,
        avg_confidence=avg_conf,
        warnings=warnings,
        vague_hits=all_vague_hits,
    )


def format_followup_message(analysis: Analysis) -> str:
    if not analysis.questions:
        return "Thanks for the clear brief! Everything needed to quote and plan kickoff looks confirmed."
    lines = ["Hi! Thanks for sharing the project request. Before I send a firm quote and timeline, could you confirm a few quick details?", ""]
    for i, q in enumerate(analysis.questions, start=1):
        lines.append(f"{i}. [{q['field']}] {q['question']}")
    lines.extend(["", "Once confirmed, I'll send over the final scope, milestone schedule, and pricing!"])
    return "\n".join(lines)


def format_brief_markdown(analysis: Analysis) -> str:
    lines = [
        "# Project Brief (BriefReady)",
        f"**Clarity Score:** {analysis.clarity_score}/100 ({analysis.band})",
        "",
        "## Schema Completeness Matrix",
    ]
    for item in analysis.matrix:
        ev = f'"{item["evidence"]}"' if item["evidence"] else "To be confirmed"
        lines.append(f"- **{item['field']}** [{item['status']}] — {ev}")
    lines.extend(["", "## Extracted Findings"])
    for f in analysis.findings:
        q = f'"{f.quote}"' if f.quote else "To be confirmed"
        lines.append(f"- [{f.status}] **{f.category}**: {f.text} *(Quote: {q})*")
    return "\n".join(lines)


@lru_cache(maxsize=2)
def evaluate_classifier(folds: int = 5) -> dict:
    try:
        training = pd.read_csv(DATASET_PATH)
    except (FileNotFoundError, pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
        raise ValueError("The evaluation dataset is missing or invalid.") from exc
    model = _build_classifier_pipeline()
    count = min(folds, int(training["category"].value_counts().min()))
    if count < 2:
        raise ValueError("The evaluation dataset needs at least two examples per category.")
    cv = StratifiedKFold(n_splits=count, shuffle=True, random_state=42)
    predictions = cross_val_predict(model, training["text"], training["category"], cv=cv)
    labels = sorted(training["category"].unique().tolist())

    precision, recall, f1, _ = precision_recall_fscore_support(
        training["category"], predictions, average="weighted", zero_division=0
    )
    p_cls, r_cls, f_cls, sup_cls = precision_recall_fscore_support(
        training["category"], predictions, labels=labels, zero_division=0
    )
    cm = confusion_matrix(training["category"], predictions, labels=labels).tolist()
    accuracy = float((predictions == training["category"]).mean())

    per_class = {
        lbl: {
            "precision": round(float(p_cls[i]), 3),
            "recall": round(float(r_cls[i]), 3),
            "f1": round(float(f_cls[i]), 3),
            "support": int(sup_cls[i]),
        }
        for i, lbl in enumerate(labels)
    }

    return {
        "rows": len(training),
        "folds": count,
        "accuracy": round(accuracy, 3),
        "precision": round(float(precision), 3),
        "recall": round(float(recall), 3),
        "f1": round(float(f1), 3),
        "labels": labels,
        "per_class": per_class,
        "confusion_matrix": cm,
    }
