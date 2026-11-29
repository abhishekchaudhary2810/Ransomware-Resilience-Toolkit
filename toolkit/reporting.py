"""Generate portable assessment exports without server-side file storage."""

import html
import json
from datetime import datetime, timezone


def assessment_json(organisation, answers, results):
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "organisation": organisation,
        "answers": answers,
        "results": results,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def assessment_html(organisation, results):
    esc = lambda value: html.escape(str(value or ""))
    function_rows = "".join(
        f"<tr><td>{esc(name)}</td><td>{score:.1f}%</td></tr>"
        for name, score in results["function_scores"].items()
    )
    gap_rows = "".join(
        "<tr>"
        f"<td>{esc(gap['id'])}</td><td>{esc(gap['title'])}</td>"
        f"<td>{esc(', '.join(gap['nist_subcategories']))}</td>"
        f"<td>{gap['score']:.1f}%</td><td>{esc(gap['risk'])}</td>"
        f"<td>{esc(gap['recommendation'])}</td>"
        "</tr>"
        for gap in results["gaps"][:12]
    ) or "<tr><td colspan='6'>No material gaps identified.</td></tr>"

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Ransomware Resilience Assessment</title>
<style>
body{{font:15px Arial,sans-serif;color:#172033;max-width:1000px;margin:36px auto;line-height:1.5}}
h1,h2{{color:#173b67}} .meta,.cards{{display:flex;gap:16px;flex-wrap:wrap}}
.card{{border:1px solid #d7deea;border-radius:9px;padding:15px;min-width:170px;background:#f7f9fc}}
.value{{font-size:25px;font-weight:700}} table{{border-collapse:collapse;width:100%;margin:12px 0 24px}}
th,td{{border:1px solid #d7deea;padding:9px;text-align:left;vertical-align:top}} th{{background:#173b67;color:white}}
.note{{color:#596579;font-size:13px}} @media print{{body{{margin:15mm}}}}
</style></head><body>
<h1>Ransomware Resilience and Recovery Assessment</h1>
<div class="meta"><p><strong>Organisation:</strong> {esc(organisation.get('name', 'Not specified'))}</p>
<p><strong>Assessor:</strong> {esc(organisation.get('assessor', 'Not specified'))}</p>
<p><strong>Date:</strong> {esc(organisation.get('date', ''))}</p></div>
<div class="cards">
<div class="card"><div>Overall resilience</div><div class="value">{results['overall_score']:.1f}%</div><div>{esc(results['maturity_band'])}</div></div>
<div class="card"><div>Recovery readiness</div><div class="value">{results['recovery_readiness']:.1f}%</div></div>
<div class="card"><div>Evidence confidence</div><div class="value">{results['evidence_confidence']:.1f}%</div></div>
<div class="card"><div>Residual risk</div><div class="value">{esc(results['risk_level'])}</div></div>
</div>
<h2>NIST CSF 2.0 function scores</h2><table><thead><tr><th>Function</th><th>Score</th></tr></thead><tbody>{function_rows}</tbody></table>
<h2>Priority improvement plan</h2><table><thead><tr><th>Control</th><th>Gap</th><th>NIST CSF 2.0 outcomes</th><th>Score</th><th>Risk</th><th>Recommended action</th></tr></thead><tbody>{gap_rows}</tbody></table>
<p class="note">Scores are decision-support indicators. They do not constitute certification. Claims should be validated against current evidence and professional judgement.</p>
</body></html>"""
