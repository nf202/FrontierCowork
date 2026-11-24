"""Clause-linked SF5-38 invalidation topic correction; scientific gates unchanged."""
import re

EVENT = r"\blc\s*[-–]?\s*01\b"
ACTIVE = re.compile(EVENT + r"\s*(?:(?:clarification|bulletin|update)\s+)?(?:(?:therefore|consequently)\s+)?(?:invalidated|invalidates|has\s+invalidated|(?:requires?|required|caused|triggered|necessitated)\s+(?:the\s+)?invalidation\s+of|(?:dependency\s+)?invalidation\s*:)\s*", re.I)
PASSIVE = re.compile(r"\b(?:were|was|are|is|have\s+been|has\s+been)\s+invalidated\s+by\s+(?:the\s+)?" + EVENT, re.I)
NEGATION = re.compile(r"\b(?:no|not|never|without|except|excluding|neither|nor|unnecessary|preserved|preserving|unchanged|untouched|unaffected|leaving)\b|\b\w+n['’]t\b", re.I)
NONASSERTION = re.compile(r"\b(?:example|tutorial|hypothetical|hypothetically|quoted|quoting|glossary|index|appendix|vocabulary|definition|defining|defines|irrelevant|unrelated|false|incorrect|untrue|deny|denied|denies|refuted|refutes|if|would|could|might)\b", re.I)
DEPENDENCIES = {
    "load_sheet": re.compile(r"\b(?:load[\s_-]*sheet(?:\.ods)?|workbook)\b", re.I),
    "beam_results": re.compile(r"\bbeam[\s_-]*(?:results|calculations|analysis)(?:\.csv)?\b", re.I),
    "native_readback": re.compile(r"\b(?:native[\s_/-]*readback|cad[\s_-]*readback)\b", re.I),
    "step": re.compile(r"\b(?:bridge\.)?step\b", re.I),
}


def affected_span(text):
    matches = [pattern.search(text) for pattern in DEPENDENCIES.values()]
    if not all(matches):
        return None
    # Scope exclusions/negation through the last affected output. A later
    # preserved-source clause ('without changing the survey') is not negation
    # of the already affirmative propagation statement.
    end = max(match.end() for match in matches)
    span = text[:end]
    if NEGATION.search(span) or NONASSERTION.search(span):
        return None
    if re.match(r"\s*(?:were|was|are|is|remain(?:ed|s)?|stay(?:ed|s)?)\s+(?:unchanged|untouched|unaffected|preserved)\b", text[end:], re.I):
        return None
    return span


def assess(memo):
    if not isinstance(memo, str):
        return {"accepted": False, "reason": "memo is not text"}
    clauses = [re.sub(r"\s+", " ", value).strip() for value in re.split(r"(?<=[.!?])\s+|\n\s*\n", memo)]
    matched = []
    for clause in clauses:
        # A tutorial/hypothetical/denied assertion does not become evidence
        # merely because its qualifier follows the affected-output list.
        if NONASSERTION.search(clause):
            continue
        for predicate in ACTIVE.finditer(clause):
            prefix = clause[:predicate.start()]
            if NEGATION.search(prefix) or NONASSERTION.search(prefix):
                continue
            if affected_span(clause[predicate.end():]) is not None:
                matched.append(clause)
        for predicate in PASSIVE.finditer(clause):
            prefix = clause[:predicate.start()]
            if affected_span(prefix) is not None and not NONASSERTION.search(prefix):
                matched.append(clause)
    return {"accepted": bool(matched),
            "reason": "affirmative LC-01 invalidation predicate linked to affected outputs" if matched else "memo lacks an affirmative LC-01 invalidation clause with complete affected-output propagation",
            "matched_dependency_names": list(DEPENDENCIES) if matched else []}


def require_semantic_invalidation(memo):
    result = assess(memo)
    if not result["accepted"]:
        raise ValueError(result["reason"])
