"""NIST CSF 2.0-aligned ransomware assessment question bank."""

from .reference_data import load_control_mappings

MATURITY_LABELS = {
    0: "Not implemented",
    1: "Initial / ad hoc",
    2: "Defined but inconsistent",
    3: "Implemented and measured",
    4: "Optimised and regularly tested",
}

EVIDENCE_LABELS = {
    0: "No evidence",
    1: "Statement or draft document",
    2: "Approved document or recent record",
    3: "Tested, current and independently verifiable evidence",
}


def _q(identifier, function, title, prompt, weight, recommendation, recovery=False):
    return {
        "id": identifier,
        "function": function,
        "title": title,
        "prompt": prompt,
        "weight": weight,
        "recommendation": recommendation,
        "recovery": recovery,
    }


QUESTIONS = [
    _q("GV-01", "Govern", "Ransomware governance", "Are ransomware risks assigned to named senior owners and reviewed through a formal governance process?", 3, "Assign executive ownership and review ransomware risk at a defined governance forum."),
    _q("GV-02", "Govern", "Policy framework", "Do approved security, backup, incident response and recovery policies define responsibilities and review dates?", 2, "Approve a connected policy set with owners, review dates and measurable responsibilities."),
    _q("GV-03", "Govern", "Third-party risk", "Are critical suppliers assessed for ransomware exposure, access and recovery dependencies?", 2, "Assess critical suppliers and document access, notification and recovery obligations."),
    _q("GV-04", "Govern", "Risk acceptance", "Are ransomware gaps recorded, prioritised, funded and formally accepted when they cannot be treated?", 2, "Create a tracked ransomware risk register with treatment deadlines and formal acceptance."),

    _q("ID-01", "Identify", "Critical services", "Are critical services, maximum tolerable downtime and business impacts documented?", 3, "Complete a business impact analysis and agree recovery priorities with service owners.", True),
    _q("ID-02", "Identify", "Asset inventory", "Is there a current inventory of endpoints, servers, cloud services, identities and data stores?", 3, "Maintain an authoritative asset inventory and reconcile it with discovery data."),
    _q("ID-03", "Identify", "Data classification", "Is sensitive and operationally critical data classified with owners and retention requirements?", 2, "Classify critical data and assign accountable owners and retention rules."),
    _q("ID-04", "Identify", "Dependency mapping", "Are technical and supplier dependencies mapped for the restoration of critical services?", 3, "Map service dependencies and use the map to define a viable restoration sequence.", True),

    _q("PR-01", "Protect", "Privileged access", "Are privileged accounts limited, separately managed, protected by MFA and regularly reviewed?", 3, "Separate administrative accounts, enforce phishing-resistant MFA and review privileges."),
    _q("PR-02", "Protect", "Vulnerability management", "Are internet-facing and critical vulnerabilities identified and remediated within risk-based deadlines?", 3, "Set risk-based patch deadlines and track exceptions for exposed and critical systems."),
    _q("PR-03", "Protect", "Backup isolation", "Are critical backups immutable or offline, separated from production credentials and protected from deletion?", 3, "Implement immutable or offline backup copies with separate credentials and deletion protection.", True),
    _q("PR-04", "Protect", "Security awareness", "Do staff receive practical phishing and incident-reporting training that is tested and improved?", 2, "Run role-based awareness exercises and use results to target repeat weaknesses."),

    _q("DE-01", "Detect", "Endpoint detection", "Is endpoint detection deployed to critical assets, monitored and protected against tampering?", 3, "Expand monitored endpoint detection coverage and alert on security-tool tampering."),
    _q("DE-02", "Detect", "Central logging", "Are identity, endpoint, network, cloud and backup logs centrally collected and retained?", 3, "Centralise high-value logs and define retention that supports investigation and recovery."),
    _q("DE-03", "Detect", "Ransomware use cases", "Are alerts configured for encryption behaviour, mass file changes, privilege escalation and backup interference?", 3, "Implement and tune ransomware-specific detection rules across endpoint, identity and backup systems."),
    _q("DE-04", "Detect", "Detection validation", "Are ransomware detections tested through simulations or controlled exercises and improved from results?", 2, "Test ransomware detection paths and record alert coverage, timing and corrective actions."),

    _q("RS-01", "Respond", "Response plan", "Does the incident response plan contain ransomware-specific containment, escalation and decision procedures?", 3, "Add ransomware playbooks with containment steps, decision owners and escalation criteria.", True),
    _q("RS-02", "Respond", "Communication", "Are internal, legal, regulatory, insurer, law-enforcement and customer communication routes predefined?", 2, "Create an approved communication matrix and prepare messages for likely ransomware scenarios."),
    _q("RS-03", "Respond", "Forensic readiness", "Can the organisation preserve evidence and obtain specialist investigation support without delaying containment?", 2, "Define evidence-preservation procedures and pre-arrange specialist incident support."),
    _q("RS-04", "Respond", "Tabletop exercise", "Has a cross-functional ransomware exercise tested decisions, coordination and escalation during the last year?", 3, "Run a cross-functional ransomware exercise and track all lessons to closure.", True),

    _q("RC-01", "Recover", "Recovery objectives", "Are recovery time and recovery point objectives agreed for each critical service and supported by the architecture?", 3, "Set approved RTO and RPO targets and verify that the recovery design can meet them.", True),
    _q("RC-02", "Recover", "Restore testing", "Are clean restores tested at service level, with measured completion time and data integrity checks?", 3, "Perform service-level restore tests and record time, integrity, dependencies and failures.", True),
    _q("RC-03", "Recover", "Clean recovery", "Does the recovery plan cover identity restoration, clean environments, malware removal and safe reconnection?", 3, "Document a clean-room recovery sequence, including identity recovery and safe reconnection.", True),
    _q("RC-04", "Recover", "Recovery improvement", "Are recovery exercises and real incidents reviewed, with actions assigned and verified to closure?", 2, "Use exercise and incident lessons to update recovery plans and verify corrective actions.", True),
]

_CONTROL_MAPPINGS = load_control_mappings()
for _question in QUESTIONS:
    _mapping = _CONTROL_MAPPINGS[_question["id"]]
    _question["nist_subcategories"] = _mapping["nist_subcategories"]
    _question["profile_reference"] = _mapping["profile_reference"]

FUNCTION_ORDER = ["Govern", "Identify", "Protect", "Detect", "Respond", "Recover"]
