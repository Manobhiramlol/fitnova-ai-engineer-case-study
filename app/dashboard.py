"""Lightweight Streamlit dashboard for reviewing processed call analysis data."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import get_settings
from app.models import Call, Feedback


st.set_page_config(page_title="FitNova Call Intelligence", page_icon="📈", layout="wide")


@st.cache_resource
def get_dashboard_session():
    """Create a reusable SQLAlchemy session factory for the dashboard."""
    settings = get_settings()
    engine = create_engine(settings.database_url)
    return sessionmaker(bind=engine)


@st.cache_data
def load_calls() -> list[dict]:
    """Load all call records from SQLite into a list of dictionaries."""
    Session = get_dashboard_session()
    session = Session()
    try:
        rows = session.query(Call).order_by(Call.created_at.desc()).all()
        return [
            {
                "id": row.id,
                "audio_path": row.audio_path,
                "transcript": row.transcript,
                "score": row.score,
                "flags": row.flags_json,
                "raw_analysis": row.raw_analysis,
                "created_at": row.created_at,
                "analysis_json": row.analysis_json,
                "transcript_with_speakers": row.transcript_with_speakers,
            }
            for row in rows
        ]
    finally:
        session.close()


@st.cache_data
def load_dataframe() -> pd.DataFrame:
    """Load dashboard data into a pandas DataFrame."""
    records = load_calls()
    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"], utc=True, errors="coerce")
    return df


@st.cache_data
def parse_analysis_json(df: pd.DataFrame) -> pd.DataFrame:
    """Expand analysis_json into rubric and issue-tag columns."""
    if df.empty:
        return df

    expanded: list[dict] = []
    for _, row in df.iterrows():
        payload = {}
        if isinstance(row.get("analysis_json"), str) and row["analysis_json"]:
            try:
                payload = pd.read_json(row["analysis_json"], typ="series").to_dict()
            except Exception:
                payload = {}
        expanded.append(
            {
                "overall_score": payload.get("overall_score", row.get("score", 0)),
                "needs_discovery": payload.get("needs_discovery"),
                "rapport": payload.get("rapport"),
                "objection_handling": payload.get("objection_handling"),
                "compliance": payload.get("compliance"),
                "trial_booking": payload.get("trial_booking"),
                "summary": payload.get("summary", ""),
                "issue_tags": payload.get("issue_tags", []),
                "flags": payload.get("flags", []),
            }
        )
    return pd.DataFrame(expanded)


def build_dashboard_df() -> pd.DataFrame:
    """Build a dashboard-ready DataFrame with derived columns."""
    df = load_dataframe()
    if df.empty:
        return df

    analysis_df = parse_analysis_json(df)
    combined = pd.concat([df.reset_index(drop=True), analysis_df.reset_index(drop=True)], axis=1)

    def map_advisor(audio_path: str) -> str:
        if "hinglish" in audio_path.lower():
            return "Priya Sharma"
        return "Alex Johnson"


    def map_team(audio_path: str) -> str:
        if "hinglish" in audio_path.lower():
            return "South Sales"
        return "North Sales"


    combined["advisor"] = combined["audio_path"].apply(map_advisor)
    combined["team"] = combined["audio_path"].apply(map_team)
    combined["organization"] = "FitNova India"
    combined["score"] = combined["score"].fillna(0).astype(int)
    combined["overall_score"] = combined["overall_score"].fillna(combined["score"]).astype(int)
    return combined


def render_empty_state() -> None:
    """Show a friendly empty-state message when no calls exist."""
    st.info("No processed calls are available yet. Run the pipeline once to populate the dashboard.")


def render_sales_director(df: pd.DataFrame) -> None:
    """Render the Sales Director page."""
    st.title("Sales Director")
    if df.empty:
        render_empty_state()
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("Total processed calls", len(df))
    col2.metric("Overall average quality score", round(float(df["overall_score"].mean()), 1))
    col3.metric("Recent calls", len(df.head(10)))

    st.subheader("Calls by team")
    team_counts = df.groupby("team", dropna=False).size().sort_values(ascending=False)
    st.bar_chart(team_counts)

    st.subheader("Calls by advisor")
    advisor_counts = df.groupby("advisor", dropna=False).size().sort_values(ascending=False)
    st.bar_chart(advisor_counts)

    st.subheader("Top recurring issue tags")
    issue_tags = []
    for tags in df["issue_tags"].dropna():
        if isinstance(tags, list):
            issue_tags.extend(tags)
    if issue_tags:
        tag_counts = pd.Series(issue_tags).value_counts().head(10)
        st.bar_chart(tag_counts)
    else:
        st.write("No issue tags recorded yet.")

    st.subheader("Average rubric scores")
    rubric_cols = ["needs_discovery", "rapport", "objection_handling", "compliance", "trial_booking"]
    rubric_avg = df[rubric_cols].mean().dropna()
    st.bar_chart(rubric_avg)

    st.subheader("Recent calls")
    recent = df[["id", "created_at", "score", "overall_score", "advisor", "team", "summary"]].sort_values("created_at", ascending=False)
    st.dataframe(recent.head(20), use_container_width=True, hide_index=True)


def render_team_leader(df: pd.DataFrame) -> None:
    """Render the Team Leader page."""
    st.title("Team Leader")
    if df.empty:
        render_empty_state()
        return

    team_options = sorted(pd.Series(df["team"].dropna().unique()).tolist())
    selected_team = st.selectbox("Select team", team_options)
    team_df = df[df["team"] == selected_team]

    if team_df.empty:
        st.info("No calls found for the selected team.")
        return

    col1, col2, col3 = st.columns(3)
    col1.metric("Team average score", round(float(team_df["overall_score"].mean()), 1))
    col2.metric("Advisors in team", len(team_df["advisor"].dropna().unique()))
    col3.metric("Calls needing coaching", int((team_df["overall_score"] < 7).sum()))

    st.subheader("Common issue tags")
    issue_tags = []
    for tags in team_df["issue_tags"].dropna():
        if isinstance(tags, list):
            issue_tags.extend(tags)
    if issue_tags:
        tag_counts = pd.Series(issue_tags).value_counts().head(10)
        st.bar_chart(tag_counts)
    else:
        st.write("No issue tags recorded yet.")

    st.subheader("Average rubric scores")
    rubric_cols = ["needs_discovery", "rapport", "objection_handling", "compliance", "trial_booking"]
    rubric_avg = team_df[rubric_cols].mean().dropna()
    st.bar_chart(rubric_avg)

    st.subheader("Recent team calls")
    recent = team_df[["id", "created_at", "advisor", "score", "overall_score", "summary"]].sort_values("created_at", ascending=False)
    st.dataframe(recent.head(20), use_container_width=True, hide_index=True)


def render_advisor(df: pd.DataFrame) -> None:
    """Render the Advisor page."""
    st.title("Advisor")
    if df.empty:
        render_empty_state()
        return

    advisor_options = sorted(pd.Series(df["advisor"].dropna().unique()).tolist())
    selected_advisor = st.selectbox("Select advisor", advisor_options)
    advisor_df = df[df["advisor"] == selected_advisor].sort_values("created_at", ascending=False)

    if advisor_df.empty:
        st.info("No calls found for the selected advisor.")
        return

    col1, col2 = st.columns(2)
    col1.metric("Calls logged", len(advisor_df))
    col2.metric("Latest score", int(advisor_df.iloc[0]["overall_score"]))

    st.subheader("Personal call history")
    st.dataframe(advisor_df[["id", "created_at", "score", "overall_score", "summary"]].head(20), use_container_width=True, hide_index=True)

    st.subheader("Personal score trend")
    trend_df = advisor_df[["created_at", "overall_score"]].dropna().sort_values("created_at")
    if not trend_df.empty:
        st.line_chart(trend_df.set_index("created_at"))

    st.subheader("Rubric breakdown")
    rubric_cols = ["needs_discovery", "rapport", "objection_handling", "compliance", "trial_booking"]
    rubric_avg = advisor_df[rubric_cols].mean().dropna()
    st.bar_chart(rubric_avg)

    st.subheader("Flagged issues")
    issues = []
    for flags in advisor_df["flags"].dropna():
        if isinstance(flags, list):
            issues.extend(flags)
    if issues:
        issue_df = pd.DataFrame(issues)
        st.dataframe(issue_df, use_container_width=True, hide_index=True)
    else:
        st.write("No flagged issues recorded yet.")

    st.subheader("Gemini summary")
    summary_text = advisor_df.iloc[0].get("summary") or "No summary available."
    st.write(summary_text)

    for _, row in advisor_df.head(10).iterrows():
        st.markdown(f"### Call {int(row['id'])}")
        with st.expander(f"Contest Analysis for call {int(row['id'])}"):
            feedback_text = st.text_area(
                "Describe why you want to contest this analysis",
                key=f"feedback_{int(row['id'])}",
            )
            if st.button("Submit Feedback", key=f"submit_{int(row['id'])}"):
                if feedback_text.strip():
                    Session = get_dashboard_session()
                    session = Session()
                    try:
                        session.add(
                            Feedback(
                                call_id=int(row['id']),
                                advisor_id=str(selected_advisor),
                                feedback_text=feedback_text.strip(),
                                status="Pending",
                            )
                        )
                        session.commit()
                        st.success("Feedback submitted successfully.")
                    except Exception as exc:
                        st.error(f"Could not save feedback: {exc}")
                        session.rollback()
                    finally:
                        session.close()
                else:
                    st.warning("Please enter feedback before submitting.")

        st.write(f"Current Status: Pending")


def main() -> None:
    """Run the Streamlit dashboard."""
    df = build_dashboard_df()
    pages = {
        "Sales Director": render_sales_director,
        "Team Leader": render_team_leader,
        "Advisor": render_advisor,
    }
    page = st.sidebar.radio("Navigate", list(pages.keys()))
    pages[page](df)


if __name__ == "__main__":
    main()
