"""Representation-neutral presence check for the public metrology/datum rationale.

This checks explanatory content, not engineering correctness (native gates do
that). JSON keys can provide context, but keys, numbers, booleans, and serialized
metadata cannot themselves satisfy the rationale. No minimum length is imposed.
"""
import re


DATUM = re.compile(r'\b(?:datum|origin|coordinates?|alignment|reference\s+(?:frame|surface)|machine[_ ]?a|zero)\b|基准|坐标|原点|对齐', re.I)
METROLOGY = re.compile(r'\b(?:metrology|scan|measure\w*|residual\w*|drawing|nominal|noise|outlier\w*|calibrat\w*|tolerance\w*|probe|specification|optical|samples?|sensor\w*|inspection|point\s+cloud|depth\s*map|deviation\w*|readings?|profile|scatter)\b|计量|测量|扫描|残差|图纸|名义|噪声|公差|校准|采样|传感|光学|轮廓', re.I)
RELATION = re.compile(r'\b(?:use|used|using|choose|chose|chosen|select\w*|retain\w*|preserv\w*|reject\w*|discard\w*|ignor\w*|treat\w*|trust\w*|align\w*|anchor\w*|adopt\w*|derive\w*|resolve\w*|govern\w*|define\w*|based|because|therefore|instead|rather|indicat\w*|consistent|inconsistent|agree\w*|disagree\w*|supersed\w*|keep|kept|follow\w*|prefer\w*|offset\w*)\b|采用|选择|保留|保持|拒绝|忽略|依据|因为|因此|对齐|定义|校准|修正|覆盖', re.I)
DETAIL = re.compile(r'\b(?:top\s+(?:face|surface)|left\s+(?:fixture\s+)?shoulder|bottom\s+(?:face|surface)|fixture\s+shoulder|coordinate\s+frame|depth|pocket|p1|b1|r1|dimension\w*|reading\w*|uncertainty|residual\w*|noise|outlier\w*|nominal|drawing|tolerance\w*|scan|measure\w*)\b|(?:\b[xyz]\s*(?:=|:)?\s*[+-]?\d)|\d\s*(?:mm|毫米)|顶面|底面|肩部|深度|孔|残差|噪声|公差|扫描|图纸|测量', re.I)
ASSIGNMENT = re.compile(r'[=:]|\b(?:is|are|at|as|from|against|versus)\b|为|是|相对', re.I)


def rationale_decision(value):
    """Return non-secret evidence of relevant explanatory string content.

    Accept a string, nested dict or list. Traversal reads string values directly;
    it never calls str/json.dumps on candidate structures to manufacture prose.
    Domain terms in keys alone cannot turn irrelevant values into an explanation.
    """
    if not isinstance(value, (str, dict, list)):
        raise ValueError('metrology/datum decision rationale missing')
    leaves = []
    def visit(item, context):
        if isinstance(item, str):
            if item.strip():
                leaves.append((context, item.strip()))
        elif isinstance(item, dict):
            for key, child in item.items():
                if isinstance(key, str):
                    visit(child, context + ' ' + key.replace('_', ' ').replace('-', ' '))
        elif isinstance(item, list):
            for child in item:
                visit(child, context)
        # Null, booleans and numeric metadata are not explanations.
    visit(value, '')
    if not leaves:
        raise ValueError('metrology/datum decision rationale missing')
    datum = metrology = explanatory = False
    relevant_leaves = 0
    for context, text in leaves:
        # A relation with a technical detail is a narrative explanation. A
        # contextual field can also express a concrete assignment, e.g.
        # datum_A: "top face at Z14". Mere labels/keyword lists do not suffice.
        technical = bool(DETAIL.search(text))
        narrative = technical and bool(RELATION.search(text) or ASSIGNMENT.search(text))
        datum_here = bool(DATUM.search(context + ' ' + text)) and narrative
        metrology_here = bool(METROLOGY.search(context + ' ' + text)) and narrative
        if datum_here or metrology_here:
            relevant_leaves += 1
        datum |= datum_here
        metrology |= metrology_here
        explanatory |= narrative
    if not (datum and metrology and explanatory):
        raise ValueError('metrology/datum decision must explain the relevant source and datum choice')
    return {'accepted': True, 'representation': type(value).__name__,
            'datum_explanation_present': datum, 'metrology_explanation_present': metrology,
            'relevant_text_leaves': relevant_leaves,
            'check_scope': 'Conservative content-presence heuristic, not complete semantic or engineering correctness; independently reviewed explanation and every downstream native/resource/hash gate remain required.'}
