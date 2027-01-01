"""Minimal analyst UI using the versioned FastAPI polling contract."""

import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")


def _get(path: str) -> requests.Response:
    return requests.get(f"{API_URL}{path}", headers={"X-Role": "analyst"}, timeout=10)


st.set_page_config(page_title="Agentic Credit Intelligence", layout="wide")
st.title("Agentic Credit Intelligence")
st.caption("Synthetic-only decision-support demonstration; human review remains mandatory.")

borrower_id = st.selectbox("Borrower", ["BRW-0001", "BRW-0002", "BRW-0003"])
history_response = _get(f"/v1/companies/{borrower_id}/history")
if history_response.ok:
    history = history_response.json()
    periods = [item["period"] for item in history]
    selected_period = st.selectbox("Reporting period", periods)
    if st.button("Start investigation"):
        response = requests.post(
            f"{API_URL}/v1/investigations",
            headers={"X-Role": "analyst"},
            json={
                "borrower_id": borrower_id,
                "period": selected_period,
                "trigger": "manual_ui",
                "idempotency_key": f"ui-{borrower_id}-{selected_period}",
            },
            timeout=10,
        )
        if response.ok:
            st.session_state["run_id"] = response.json()["run_id"]
        else:
            st.error(response.text)

run_id = st.session_state.get("run_id")
if run_id:
    status_response = _get(f"/v1/investigations/{run_id}")
    if status_response.ok:
        investigation = status_response.json()
        st.progress(investigation["progress"] / 100, text=investigation["status"])
        if investigation.get("report_id"):
            report_response = _get(f"/v1/reports/{investigation['report_id']}")
            if report_response.ok:
                report = report_response.json()
                st.subheader("Evidence-backed report")
                st.write(
                    {
                        "risk_band": report["risk_band"],
                        "review_status": report["review_status"],
                    }
                )
                for finding in report["findings"]:
                    st.info(f"{finding['claim']} — evidence: {finding['evidence_refs']}")
