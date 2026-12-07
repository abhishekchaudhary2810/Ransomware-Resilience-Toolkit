"""Streamlit user interface for the ransomware resilience toolkit."""

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from toolkit.questions import EVIDENCE_LABELS, FUNCTION_ORDER, MATURITY_LABELS, QUESTIONS
from toolkit.reporting import assessment_html, assessment_json
from toolkit.scoring import calculate_assessment
from toolkit.csv_io import assessment_to_csv, load_sample_profiles, parse_assessment_csv
from toolkit.reference_data import (
    load_cisa_kev_summary,
    load_nist_outcomes,
    load_source_manifest,
    load_uk_benchmarks,
)
from toolkit.storage import initialise_database, list_assessments, load_assessment, save_assessment


st.set_page_config(
    page_title="Ransomware Resilience Toolkit",
    page_icon="🛡️",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1250px; padding-top: 1.5rem;}
    [data-testid="stMetric"] {border: 1px solid #dce3ed; border-radius: 10px; padding: 12px;}
    .small-note {color: #5d6878; font-size: .88rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


def initialise_state():
    if "answers" not in st.session_state:
        st.session_state.answers = {}
    if "organisation" not in st.session_state:
        st.session_state.organisation = {
            "name": "",
            "sector": "",
            "assessor": "",
            "date": date.today().isoformat(),
        }
    organisation = st.session_state.organisation
    st.session_state.setdefault("org_name", organisation["name"])
    st.session_state.setdefault("org_sector", organisation["sector"])
    st.session_state.setdefault("org_assessor", organisation["assessor"])
    st.session_state.setdefault("org_date", date.fromisoformat(organisation["date"]))


def apply_pending_assessment():
    """Apply imported data before Streamlit creates the assessment widgets."""
    pending = st.session_state.pop("pending_assessment", None)
    if not pending:
        return
    organisation = pending["organisation"]
    if not organisation.get("date"):
        organisation["date"] = date.today().isoformat()
    st.session_state.organisation = organisation
    st.session_state.answers = pending["answers"]
    st.session_state.org_name = organisation["name"]
    st.session_state.org_sector = organisation["sector"]
    st.session_state.org_assessor = organisation["assessor"]
    st.session_state.org_date = date.fromisoformat(organisation["date"])
    for key in list(st.session_state):
        if key.startswith(("maturity_", "evidence_", "evidence_note_", "action_note_")):
            del st.session_state[key]


def queue_assessment(organisation, answers):
    st.session_state.pending_assessment = {
        "organisation": organisation,
        "answers": answers,
    }
    st.rerun()


def answer_for(question_id):
    return st.session_state.answers.setdefault(
        question_id,
        {"maturity": 0, "evidence": 0, "evidence_note": "", "action_note": ""},
    )


def radar_chart(scores):
    categories = list(scores.keys())
    values = list(scores.values())
    figure = go.Figure(
        data=[
            go.Scatterpolar(
                r=values + values[:1],
                theta=categories + categories[:1],
                fill="toself",
                line_color="#1f6f8b",
                fillcolor="rgba(31,111,139,.25)",
                name="Score",
            )
        ]
    )
    figure.update_layout(
        polar={"radialaxis": {"visible": True, "range": [0, 100]}},
        showlegend=False,
        height=390,
        margin={"l": 50, "r": 50, "t": 30, "b": 30},
    )
    return figure


initialise_state()
apply_pending_assessment()
initialise_database()

st.title("🛡️ Ransomware Resilience and Recovery Assessment")
st.caption("An evidence-based NIST CSF 2.0 decision-support prototype")

with st.sidebar:
    st.header("Assessment details")
    org = st.session_state.organisation
    org["name"] = st.text_input("Organisation", placeholder="Example Ltd", key="org_name")
    org["sector"] = st.text_input("Sector", placeholder="Financial services", key="org_sector")
    org["assessor"] = st.text_input("Assessor", placeholder="Name or role", key="org_assessor")
    org["date"] = st.date_input("Assessment date", key="org_date").isoformat()
    answered = sum(
        1
        for q in QUESTIONS
        if q["id"] in st.session_state.answers
        and (
            st.session_state.answers[q["id"]]["maturity"] > 0
            or st.session_state.answers[q["id"]]["evidence"] > 0
            or st.session_state.answers[q["id"]]["evidence_note"]
        )
    )
    st.progress(answered / len(QUESTIONS), text=f"Assessment progress: {answered}/{len(QUESTIONS)} controls")
    st.markdown("---")
    st.caption("Prototype only. Validate results with current evidence and professional judgement.")

assessment_tab, dashboard_tab, data_tab, official_tab, method_tab = st.tabs(
    [
        "1. Complete assessment",
        "2. Results and report",
        "3. Data management",
        "4. Official evidence",
        "5. Scoring method",
    ]
)

with assessment_tab:
    st.info(
        "Select the current maturity and evidence strength for every control. "
        "A high maturity claim with weak evidence will receive a reduced score."
    )
    function_tabs = st.tabs(FUNCTION_ORDER)
    for function_tab, function in zip(function_tabs, FUNCTION_ORDER):
        with function_tab:
            function_questions = [q for q in QUESTIONS if q["function"] == function]
            for question in function_questions:
                answer = answer_for(question["id"])
                with st.expander(f"{question['id']} · {question['title']}", expanded=True):
                    st.write(question["prompt"])
                    st.caption(
                        "NIST CSF 2.0 ransomware outcomes: "
                        + ", ".join(question["nist_subcategories"])
                    )
                    left, right = st.columns(2)
                    with left:
                        maturity = st.select_slider(
                            "Current maturity",
                            options=list(MATURITY_LABELS),
                            value=answer["maturity"],
                            format_func=lambda value: f"{value} — {MATURITY_LABELS[value]}",
                            key=f"maturity_{question['id']}",
                        )
                    with right:
                        evidence = st.select_slider(
                            "Evidence strength",
                            options=list(EVIDENCE_LABELS),
                            value=answer["evidence"],
                            format_func=lambda value: f"{value} — {EVIDENCE_LABELS[value]}",
                            key=f"evidence_{question['id']}",
                        )
                    note_left, note_right = st.columns(2)
                    with note_left:
                        evidence_note = st.text_area(
                            "Evidence reference",
                            value=answer["evidence_note"],
                            placeholder="Policy name, test date, log reference or document link",
                            height=80,
                            key=f"evidence_note_{question['id']}",
                        )
                    with note_right:
                        action_note = st.text_area(
                            "Assessor note",
                            value=answer["action_note"],
                            placeholder="Context, exception or planned action",
                            height=80,
                            key=f"action_note_{question['id']}",
                        )
                    st.session_state.answers[question["id"]] = {
                        "maturity": maturity,
                        "evidence": evidence,
                        "evidence_note": evidence_note,
                        "action_note": action_note,
                    }

results = calculate_assessment(st.session_state.answers)

with dashboard_tab:
    metric_columns = st.columns(4)
    metric_columns[0].metric("Overall resilience", f"{results['overall_score']:.1f}%", results["maturity_band"])
    metric_columns[1].metric("Recovery readiness", f"{results['recovery_readiness']:.1f}%")
    metric_columns[2].metric("Evidence confidence", f"{results['evidence_confidence']:.1f}%")
    metric_columns[3].metric("Residual risk", results["risk_level"])

    chart_col, score_col = st.columns([1.2, 1])
    with chart_col:
        st.subheader("Capability profile")
        st.plotly_chart(radar_chart(results["function_scores"]), width="stretch")
    with score_col:
        st.subheader("Function scores")
        score_frame = pd.DataFrame(
            {"Function": results["function_scores"].keys(), "Score": results["function_scores"].values()}
        ).set_index("Function")
        st.bar_chart(score_frame, horizontal=True, color="#1f6f8b")

    st.subheader("Prioritised improvement plan")
    if results["gaps"]:
        gap_frame = pd.DataFrame(
            [
                {
                    "Priority": index,
                    "Control": gap["id"],
                    "Function": gap["function"],
                    "Gap": gap["title"],
                    "NIST CSF outcomes": ", ".join(gap["nist_subcategories"]),
                    "Score": gap["score"],
                    "Risk": gap["risk"],
                    "Recommended action": gap["recommendation"],
                }
                for index, gap in enumerate(results["gaps"], start=1)
            ]
        )
        st.dataframe(
            gap_frame,
            hide_index=True,
            width="stretch",
            column_config={"Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f%%")},
        )
    else:
        st.success("No control scored below the 75% improvement threshold.")

    st.subheader("Download assessment")
    report_col, data_col = st.columns(2)
    report_col.download_button(
        "Download HTML report",
        data=assessment_html(st.session_state.organisation, results),
        file_name="ransomware_resilience_report.html",
        mime="text/html",
        width="stretch",
    )
    data_col.download_button(
        "Download assessment JSON",
        data=assessment_json(st.session_state.organisation, st.session_state.answers, results),
        file_name="ransomware_resilience_assessment.json",
        mime="application/json",
        width="stretch",
    )

with data_tab:
    st.subheader("SQLite assessment storage")
    st.write(
        "Save assessment snapshots locally, then reload them for comparison or further review. "
        "The database is stored in `data/assessments.db`."
    )
    save_col, saved_col = st.columns([1, 1.4])
    with save_col:
        if st.button("Save current assessment", type="primary", width="stretch"):
            assessment_id = save_assessment(st.session_state.organisation, st.session_state.answers, results)
            st.success(f"Assessment #{assessment_id} saved to SQLite.")
    with saved_col:
        saved_assessments = list_assessments()
        if saved_assessments:
            saved_options = {
                f"#{item['id']} · {item['organisation_name']} · {item['overall_score']:.1f}%": item["id"]
                for item in saved_assessments
            }
            saved_label = st.selectbox("Saved assessment", list(saved_options))
            if st.button("Load selected assessment", width="stretch"):
                saved = load_assessment(saved_options[saved_label])
                queue_assessment(saved["organisation"], saved["answers"])
        else:
            st.info("No assessments have been saved yet.")

    st.markdown("---")
    st.subheader("Sample case-study dataset")
    profiles = load_sample_profiles()
    profile_options = {profile["label"]: profile_id for profile_id, profile in profiles.items()}
    selected_profile = st.selectbox("Demonstration profile", list(profile_options))
    selected = profiles[profile_options[selected_profile]]
    profile_results = calculate_assessment(selected["answers"])
    preview_columns = st.columns(4)
    preview_columns[0].metric("Expected level", selected["expected_band"])
    preview_columns[1].metric("Calculated score", f"{profile_results['overall_score']:.1f}%")
    preview_columns[2].metric("Recovery", f"{profile_results['recovery_readiness']:.1f}%")
    preview_columns[3].metric("Evidence", f"{profile_results['evidence_confidence']:.1f}%")
    if st.button("Load sample into assessment", width="stretch"):
        queue_assessment(selected["organisation"], selected["answers"])

    st.markdown("---")
    st.subheader("CSV import and export")
    export_col, import_col = st.columns(2)
    with export_col:
        st.download_button(
            "Export current assessment as CSV",
            data=assessment_to_csv(st.session_state.organisation, st.session_state.answers),
            file_name="ransomware_assessment.csv",
            mime="text/csv",
            width="stretch",
        )
        st.caption("The exported file contains one row for each of the 24 controls.")
    with import_col:
        uploaded_csv = st.file_uploader("Import an assessment CSV", type=["csv"])
        if uploaded_csv is not None and st.button("Validate and import CSV", width="stretch"):
            try:
                imported_org, imported_answers = parse_assessment_csv(uploaded_csv)
            except ValueError as error:
                st.error(str(error))
            else:
                queue_assessment(imported_org, imported_answers)

with official_tab:
    nist_outcomes = load_nist_outcomes()
    uk_benchmarks = load_uk_benchmarks()
    cisa_summary = load_cisa_kev_summary()
    manifest = load_source_manifest()

    st.subheader("Official data currently used")
    unique_mapped_outcomes = {
        outcome
        for question in QUESTIONS
        for outcome in question["nist_subcategories"]
    }
    source_columns = st.columns(4)
    source_columns[0].metric("NIST CSF outcomes", len(nist_outcomes))
    source_columns[1].metric("Mapped ransomware outcomes", len(unique_mapped_outcomes))
    source_columns[2].metric("CISA KEV records", f"{cisa_summary['total_count']:,}")
    source_columns[3].metric("Ransomware-linked KEVs", f"{cisa_summary['ransomware_count']:,}")

    st.subheader("NIST CSF 2.0 and ransomware-profile mapping")
    mapping_rows = []
    for question in QUESTIONS:
        for subcategory in question["nist_subcategories"]:
            official = nist_outcomes.get(subcategory, {})
            mapping_rows.append(
                {
                    "Toolkit control": question["id"],
                    "Control title": question["title"],
                    "NIST outcome": subcategory,
                    "Official outcome text": official.get("outcome", "Not found in current CSF export"),
                    "Ransomware profile": question["profile_reference"],
                }
            )
    st.dataframe(pd.DataFrame(mapping_rows), hide_index=True, width="stretch")

    st.subheader("UK Cyber Security Breaches Survey 2025/2026 benchmarks")
    benchmark_options = {row["label"]: row for row in uk_benchmarks}
    selected_benchmark_label = st.selectbox("Benchmark measure", list(benchmark_options))
    benchmark = benchmark_options[selected_benchmark_label]
    benchmark_frame = pd.DataFrame(
        {
            "Organisation group": ["All businesses", "Micro", "Small", "Medium", "Large", "Charities"],
            "Reported adoption (%)": [
                benchmark["business_total"],
                benchmark["micro"],
                benchmark["small"],
                benchmark["medium"],
                benchmark["large"],
                benchmark["charity_total"],
            ],
        }
    ).set_index("Organisation group")
    st.bar_chart(benchmark_frame, color="#245b78")
    st.caption(
        f"Official table: {benchmark['source_table']}. Business respondents: "
        f"{int(benchmark['business_respondents']):,}; charity respondents: "
        f"{int(benchmark['charity_respondents']):,}. These are contextual adoption "
        "benchmarks, not target maturity scores."
    )

    st.subheader("CISA ransomware-linked exploited vulnerabilities")
    st.caption(
        f"Catalog version {cisa_summary['catalog_version']}; released "
        f"{cisa_summary['date_released']}. Only entries marked by CISA as known "
        "ransomware campaign use are shown."
    )
    kev_rows = [
        {
            "CVE": item.get("cveID"),
            "Vendor": item.get("vendorProject"),
            "Product": item.get("product"),
            "Date added": item.get("dateAdded"),
            "Required action": item.get("requiredAction"),
        }
        for item in cisa_summary["recent_ransomware"]
    ]
    st.dataframe(pd.DataFrame(kev_rows), hide_index=True, width="stretch")
    vendor_frame = pd.DataFrame(
        cisa_summary["top_ransomware_vendors"], columns=["Vendor", "Ransomware-linked KEVs"]
    ).set_index("Vendor")
    st.bar_chart(vendor_frame, color="#a33d3d")

    with st.expander("Source provenance"):
        st.json(manifest)

with method_tab:
    st.subheader("Transparent scoring model")
    st.markdown(
        """
        Each control receives a maturity value from **0 to 4**. This is converted
        to a percentage. The percentage is then adjusted by the evidence factor:

        | Evidence level | Factor |
        |---|---:|
        | No evidence | 0.55 |
        | Statement or draft | 0.70 |
        | Approved document or recent record | 0.85 |
        | Tested and independently verifiable | 1.00 |

        Critical controls have a weight of 3. Important supporting controls have
        a weight of 2. Function and overall scores use these weights. Recovery
        readiness is calculated from the controls that directly affect service
        restoration, response coordination and clean recovery.

        **Important limitation:** the score represents the evidence supplied to
        the assessment. It is not proof that an organisation is secure and it is
        not a NIST certification.
        """
    )
