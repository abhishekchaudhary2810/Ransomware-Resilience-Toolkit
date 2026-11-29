"""Transparent scoring and prioritisation logic."""

from collections import defaultdict

from .questions import FUNCTION_ORDER, QUESTIONS

EVIDENCE_FACTORS = {0: 0.55, 1: 0.70, 2: 0.85, 3: 1.00}


def maturity_band(score):
    if score < 25:
        return "Initial"
    if score < 50:
        return "Developing"
    if score < 75:
        return "Defined"
    if score < 90:
        return "Managed"
    return "Optimised"


def risk_level(score):
    if score < 40:
        return "Critical"
    if score < 60:
        return "High"
    if score < 75:
        return "Medium"
    return "Low"


def _normalise_answer(answer):
    answer = answer or {}
    return {
        "maturity": max(0, min(4, int(answer.get("maturity", 0)))),
        "evidence": max(0, min(3, int(answer.get("evidence", 0)))),
        "evidence_note": str(answer.get("evidence_note", "")).strip(),
        "action_note": str(answer.get("action_note", "")).strip(),
    }


def calculate_assessment(answers):
    """Calculate weighted scores from a mapping keyed by question ID."""
    control_results = []
    function_points = defaultdict(float)
    function_weights = defaultdict(float)
    total_points = total_weight = 0.0
    evidence_points = evidence_weight = 0.0
    recovery_points = recovery_weight = 0.0

    for question in QUESTIONS:
        answer = _normalise_answer(answers.get(question["id"]))
        base_score = answer["maturity"] / 4 * 100
        adjusted_score = base_score * EVIDENCE_FACTORS[answer["evidence"]]
        weight = question["weight"]
        weighted_points = adjusted_score * weight

        result = {
            **question,
            **answer,
            "base_score": round(base_score, 1),
            "score": round(adjusted_score, 1),
            "risk": risk_level(adjusted_score),
            "priority": round((100 - adjusted_score) * weight, 1),
        }
        control_results.append(result)
        function_points[question["function"]] += weighted_points
        function_weights[question["function"]] += weight
        total_points += weighted_points
        total_weight += weight
        evidence_points += answer["evidence"] / 3 * 100 * weight
        evidence_weight += weight
        if question["recovery"]:
            recovery_points += weighted_points
            recovery_weight += weight

    function_scores = {
        function: round(function_points[function] / function_weights[function], 1)
        for function in FUNCTION_ORDER
    }
    overall = round(total_points / total_weight, 1)
    confidence = round(evidence_points / evidence_weight, 1)
    recovery = round(recovery_points / recovery_weight, 1)
    gaps = sorted(
        [item for item in control_results if item["score"] < 75],
        key=lambda item: (-item["priority"], item["id"]),
    )

    return {
        "overall_score": overall,
        "maturity_band": maturity_band(overall),
        "risk_level": risk_level(overall),
        "evidence_confidence": confidence,
        "recovery_readiness": recovery,
        "function_scores": function_scores,
        "controls": control_results,
        "gaps": gaps,
    }
