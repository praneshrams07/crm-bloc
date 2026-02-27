"""Streamlit CRM application.

Pages:
- Add Sales Caller
- View Sales Callers (editable table)
- View Leads
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable

import pandas as pd
import streamlit as st
from sqlalchemy import select, text, update

from db import get_sessionmaker
from models import Lead, SalesCaller


@dataclass(frozen=True)
class Page:
    title: str
    key: str


PAGES = [
    Page(title="Add Sales Caller", key="add_caller"),
    Page(title="View Sales Callers", key="view_callers"),
    Page(title="View Leads", key="view_leads"),
]


@st.cache_resource
def _session_factory():
    return get_sessionmaker()


def _load_callers() -> pd.DataFrame:
    """Load sales callers into a DataFrame."""
    SessionLocal = _session_factory()
    with SessionLocal() as session:
        today = date.today()
        stmt = text(
            """
            SELECT
                sc.id,
                sc.name,
                sc.role,
                sc.languages,
                sc.assigned_states,
                sc.daily_limit,
                COALESCE(dac.count, 0) AS today_count,
                GREATEST(sc.daily_limit - COALESCE(dac.count, 0), 0) AS remaining_capacity
            FROM sales_callers sc
            LEFT JOIN daily_assignment_counts dac
                ON dac.caller_id = sc.id AND dac.date = :today
            ORDER BY sc.id ASC
            """
        )
        rows = session.execute(stmt, {"today": today}).mappings().all()
    return pd.DataFrame(rows)


def _load_leads() -> pd.DataFrame:
    """Load leads joined with caller name for display."""
    SessionLocal = _session_factory()
    with SessionLocal() as session:
        stmt = (
            select(
                Lead.id,
                Lead.name,
                Lead.state,
                Lead.source,
                SalesCaller.name.label("assigned_caller"),
            )
            .outerjoin(SalesCaller, Lead.assigned_caller_id == SalesCaller.id)
            .order_by(Lead.id.desc())
        )
        rows = session.execute(stmt).all()

    return pd.DataFrame(
        [
            {
                "id": row.id,
                "lead_name": row.name,
                "state": row.state,
                "source": row.source,
                "assigned_caller": row.assigned_caller or "UNASSIGNED",
            }
            for row in rows
        ]
    )


def _save_callers(rows: Iterable[dict]) -> int:
    """Persist edited caller rows. Returns the number of updated records."""
    SessionLocal = _session_factory()
    updated = 0
    with SessionLocal() as session:
        for row in rows:
            if pd.isna(row.get("id")):
                continue

            update_values = {
                "name": row.get("name") or "",
                "role": row.get("role") or None,
                "languages": row.get("languages") or None,
                "assigned_states": row.get("assigned_states") or None,
                "daily_limit": int(row.get("daily_limit") or 0),
            }

            result = session.execute(
                update(SalesCaller)
                .where(SalesCaller.id == int(row["id"]))
                .values(**update_values)
            )
            if result.rowcount:
                updated += result.rowcount
        session.commit()

    return updated


def _render_add_caller():
    st.subheader("Add Sales Caller")

    with st.form("add_caller_form", clear_on_submit=True):
        name = st.text_input("Name", placeholder="Jane Doe")
        role = st.text_input("Role", placeholder="Senior Caller")
        languages = st.text_input("Languages", placeholder="English, Spanish")
        assigned_states = st.text_input("Assigned States", placeholder="CA, NY")
        daily_limit = st.number_input("Daily Limit", min_value=0, step=1, value=0)

        submitted = st.form_submit_button("Add Caller")

    if submitted:
        if not name.strip():
            st.error("Name is required.")
            return

        SessionLocal = _session_factory()
        with SessionLocal() as session:
            caller = SalesCaller(
                name=name.strip(),
                role=role.strip() or None,
                languages=languages.strip() or None,
                assigned_states=assigned_states.strip() or None,
                daily_limit=int(daily_limit),
            )
            session.add(caller)
            session.commit()

        st.success("Sales caller added.")


def _render_view_callers():
    st.subheader("Sales Callers")

    callers_df = _load_callers()
    if callers_df.empty:
        st.info("No sales callers found.")
        return

    callers_df = callers_df.rename(
        columns={
            "id": "ID",
            "name": "Name",
            "role": "Role",
            "languages": "Languages",
            "assigned_states": "Assigned States",
            "daily_limit": "Daily Limit",
            "today_count": "Today Count",
            "remaining_capacity": "Remaining Capacity",
        }
    )

    edited_df = st.data_editor(
        callers_df,
        use_container_width=True,
        num_rows="fixed",
        column_config={
            "ID": st.column_config.NumberColumn("ID", disabled=True),
            "Daily Limit": st.column_config.NumberColumn("Daily Limit", min_value=0, step=1),
            "Today Count": st.column_config.NumberColumn("Today Count", disabled=True),
            "Remaining Capacity": st.column_config.NumberColumn("Remaining Capacity", disabled=True),
        },
        hide_index=True,
    )

    if st.button("Save Changes", type="primary"):
        updated = _save_callers(
            edited_df.rename(
                columns={
                    "ID": "id",
                    "Name": "name",
                    "Role": "role",
                    "Languages": "languages",
                    "Assigned States": "assigned_states",
                    "Daily Limit": "daily_limit",
                }
            ).to_dict(orient="records")
        )
        st.success(f"Saved {updated} change(s).")


def _render_view_leads():
    st.subheader("Leads")

    leads_df = _load_leads()
    if leads_df.empty:
        st.info("No leads found.")
        return
    if st.button("Refresh"):
        st.rerun()

    leads_df = leads_df.rename(
        columns={
            "lead_name": "Lead Name",
            "state": "State",
            "source": "Lead Source",
            "assigned_caller": "Assigned Caller",
        }
    )

    st.dataframe(leads_df, use_container_width=True, hide_index=True)


st.set_page_config(page_title="CRM Console", layout="wide")

st.title("CRM Console")

with st.sidebar:
    st.header("Navigation")
    page_title = st.radio("Go to", [page.title for page in PAGES], label_visibility="collapsed")

page_key = next(page.key for page in PAGES if page.title == page_title)

if page_key == "add_caller":
    _render_add_caller()
elif page_key == "view_callers":
    _render_view_callers()
elif page_key == "view_leads":
    _render_view_leads()
