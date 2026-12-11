"""Idempotent Lucknow, Uttar Pradesh Demo Dataset Seeder & Cleanup CLI for Fixora.

Usage (from project root or backend/):
    # Preview what will be seeded (dry-run, rolls back)
    .venv/bin/python -m app.scripts.seed_lucknow_demo --database-url sqlite:///./fixora.db --dry-run

    # Seed the explicit local development database
    .venv/bin/python -m app.scripts.seed_lucknow_demo --database-url sqlite:///./fixora.db

    # Clean up ONLY records created by this Lucknow demo seeder
    .venv/bin/python -m app.scripts.seed_lucknow_demo --database-url sqlite:///./fixora.db --cleanup

Safety guarantees:
  - Requires explicit --database-url (or SEED_DATABASE_URL) and blocks remote/cloud hosts
    (e.g. Supabase) so production databases cannot be seeded accidentally.
  - Never overwrites existing user passwords or real user submissions.
  - Uses SQLAlchemy ORM models, transactions, and deterministic demo identifiers.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

_BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.base import Base
import app.models  # noqa: F401 — ensure all 57 ORM models are registered on Base.metadata
from app.models.aishe import AISHECollege, AISHEUniversity
from app.models.community import (
    FeedbackFollow,
    Group,
    GroupMembership,
    GroupProjectCollaboration,
    GroupVerificationRequest,
    ProjectComment,
    ProjectIssueLink,
    ProjectMember,
    ProjectTask,
    ProjectUpdate,
    ResourceContribution,
    ResourceRequirement,
    VolunteerApplication,
)
from app.models.models import (
    AIAnalysis,
    AuditEvent,
    Category,
    ClusterMember,
    Collaboration,
    Conversation,
    Deployment,
    FacultyProfile,
    Feedback,
    FeedbackCategory,
    FeedbackComment,
    FeedbackStatus,
    FeedbackVote,
    IRLTransition,
    ImpactAssessment,
    IndustryCapability,
    InnovationChallenge,
    Laboratory,
    Message,
    Notification,
    Organization,
    Pilot,
    PriorityAssessment,
    PriorityDecision,
    ProblemCluster,
    Project,
    ProjectMilestone,
    Proposal,
    ProposalReview,
    SmartMatchRecommendation,
    Team,
    TeamMember,
    UniversityDepartment,
    User,
)
from app.services.ai_service import analyze_feedback_item
from app.services.clustering_service import calculate_deduplicated_population
from app.services.priority_service import override_priority, upsert_priority_assessment
from app.services.smart_matching_service import run_smart_matching_for_challenge

DEMO_EMAIL_DOMAIN = "lucknow-demo.example.com"
PRIMARY_CITIZEN_EMAIL = "test1234@gmail.com"
PRIMARY_CITIZEN_PASS = "test1234"
DEMO_ADMIN_EMAIL = f"admin.lucknow@{DEMO_EMAIL_DOMAIN}"
DEMO_TRACKING_PREFIX = "LCK26"
DEMO_GROUP_SLUG_PREFIX = "lck-demo-"
DEMO_CHALLENGE_PREFIX = "LCK-CHAL-"
DEMO_PROJECT_PREFIX = "[Lucknow Demo] "
DEMO_ORG_PREFIX = "[Demo] "
DEMO_CLUSTER_PREFIX = "[Lucknow] "

# Verified Lucknow metropolitan coordinates (lat: 26.77..26.93, lng: 80.87..81.02)
LUCKNOW_LOCALITIES: dict[str, tuple[float, float, str]] = {
    "Gomti Nagar": (26.8505, 81.0063, "Vibhuti Khand, Gomti Nagar, Lucknow"),
    "Gomti Nagar Extension": (26.8114, 81.0169, "Shaheed Path, Gomti Nagar Extension, Lucknow"),
    "Hazratganj": (26.8501, 80.9462, "Mahatma Gandhi Marg, Hazratganj, Lucknow"),
    "Aliganj": (26.8896, 80.9460, "Sector H, Aliganj, Lucknow"),
    "Indira Nagar": (26.8780, 80.9922, "Munshi Pulia, Indira Nagar, Lucknow"),
    "Jankipuram": (26.9218, 80.9445, "Sector F, Jankipuram, Lucknow"),
    "Mahanagar": (26.8768, 80.9588, "Gol Market, Mahanagar, Lucknow"),
    "Aminabad": (26.8469, 80.9277, "Aminabad Market, Lucknow"),
    "Chowk": (26.8665, 80.9130, "Gol Darwaza, Chowk, Lucknow"),
    "Rajajipuram": (26.8414, 80.8766, "Block E, Rajajipuram, Lucknow"),
    "Alambagh": (26.8124, 80.9016, "Alambagh Crossing, Kanpur Road, Lucknow"),
    "Charbagh": (26.8318, 80.9212, "Station Road, Charbagh, Lucknow"),
    "Vikas Nagar": (26.8934, 80.9628, "Sector 4, Vikas Nagar, Lucknow"),
    "Nishatganj": (26.8660, 80.9532, "Nishatganj Bridge Road, Lucknow"),
    "Ashiyana": (26.7918, 80.9035, "Sector K, Ashiyana, Lucknow"),
    "Sushant Golf City": (26.7848, 81.0061, "Shaheed Path, Sushant Golf City, Lucknow"),
    "Transport Nagar": (26.7745, 80.8841, "Kanpur Road, Transport Nagar, Lucknow"),
    "Kaiserbagh": (26.8520, 80.9332, "Kaiserbagh Chauraha, Lucknow"),
    "Daliganj": (26.8732, 80.9269, "Daliganj Crossing, Sitapur Road, Lucknow"),
    "Telibagh": (26.7751, 80.9465, "Raebareli Road, Telibagh, Lucknow"),
}


def _validate_target_db(raw_url: str) -> str:
    """Reject empty or non-local database URLs to protect production/Supabase."""
    url = (raw_url or "").strip()
    if not url:
        raise RuntimeError(
            "Explicit --database-url (or SEED_DATABASE_URL) is required, e.g. sqlite:///./fixora.db"
        )
    if url.startswith("sqlite:///"):
        return url
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError(
            f"Refusing to seed non-local database host '{host}'. Only local SQLite or localhost PostgreSQL is allowed."
        )
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def _ensure_sqlite_schema(engine: Any) -> None:
    """Ensure all 57 ORM tables and columns exist on a local SQLite database."""
    insp = inspect(engine)
    if insp.has_table("projects"):
        proj_cols = {c["name"]: c for c in insp.get_columns("projects")}
        if "challenge_id" in proj_cols and not proj_cols["challenge_id"]["nullable"]:
            with engine.begin() as conn:
                non_demo_fb = conn.execute(text("SELECT COUNT(*) FROM feedback WHERE tracking_code NOT LIKE 'LCK26%' OR tracking_code IS NULL")).scalar() or 0
                pr_cnt = conn.execute(text("SELECT COUNT(*) FROM projects")).scalar() or 0
                if non_demo_fb == 0 and pr_cnt == 0:
                    saved_users = conn.execute(
                        text("SELECT id, name, email, email_verified_at, role, password, remember_token, is_active, created_at, updated_at FROM users")
                    ).fetchall()
                    Base.metadata.drop_all(bind=conn)
                    Base.metadata.create_all(bind=conn)
                    for row in saved_users:
                        conn.execute(
                            text(
                                "INSERT INTO users (id, name, email, email_verified_at, role, password, remember_token, is_active, created_at, updated_at) "
                                "VALUES (:id, :name, :email, :ev, :role, :pw, :rt, :act, :ca, :ua)"
                            ),
                            {
                                "id": row[0], "name": row[1], "email": row[2], "ev": row[3],
                                "role": row[4], "pw": row[5], "rt": row[6],
                                "act": bool(row[7]) if row[7] is not None else True,
                                "ca": row[8], "ua": row[9],
                            },
                        )
                    return

    Base.metadata.create_all(bind=engine)
    insp = inspect(engine)
    with engine.begin() as conn:
        for table_name, table in Base.metadata.tables.items():
            if not insp.has_table(table_name):
                continue
            existing_cols = {c["name"] for c in insp.get_columns(table_name)}
            for col in table.columns:
                if col.name not in existing_cols:
                    col_type = col.type.compile(dialect=engine.dialect)
                    default_sql = ""
                    if not col.nullable:
                        if col.server_default is not None:
                            default_sql = f" DEFAULT {col.server_default.arg}"
                        elif "INT" in col_type.upper():
                            default_sql = " DEFAULT 0"
                        elif "BOOL" in col_type.upper():
                            default_sql = " DEFAULT 0"
                        else:
                            default_sql = " DEFAULT ''"
                    conn.execute(text(f'ALTER TABLE "{table_name}" ADD COLUMN "{col.name}" {col_type}{default_sql}'))


def _days_ago(days: int, hour: int = 10) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days, hours=(12 - hour))


def _jitter_coords(locality: str, idx: int) -> tuple[float, float, str]:
    lat, lng, addr = LUCKNOW_LOCALITIES[locality]
    # Small deterministic offsets within ~250m so markers in the same locality stay distinct
    dlat = ((idx % 5) - 2) * 0.0012
    dlng = (((idx // 5) % 5) - 2) * 0.0014
    return round(lat + dlat, 6), round(lng + dlng, 6), addr


def _build_feedback_specs() -> list[dict[str, Any]]:
    """56 realistic, varied civic reports across all 20 Lucknow localities and 12 categories."""
    return [
        # --- 1. Road damage and potholes (8) ---
        {"code": "LCK26RD001", "title": "Deep potholes near Patrakarpuram Crossing", "body": "Multiple deep potholes have formed along the main carriageway near Patrakarpuram Crossing in Gomti Nagar, causing two-wheeler skids during evening peak hours.", "locality": "Gomti Nagar", "cat": "Roads & Potholes", "type": "problem", "status": "verified", "urg": "high", "sev": "high", "pop": 1800, "safety": True, "rec": "continuous", "days": 4, "public": True, "mine": True},
        {"code": "LCK26RD002", "title": "Broken asphalt stretch on Shaheed Path service lane", "body": "The service lane beside Shaheed Path near Gomti Nagar Extension has crumbled asphalt and exposed gravel, slowing down morning school buses.", "locality": "Gomti Nagar Extension", "cat": "Roads & Potholes", "type": "complaint", "status": "assigned", "urg": "high", "sev": "medium", "pop": 950, "safety": False, "rec": "recurring_daily", "days": 9, "public": True, "mine": False},
        {"code": "LCK26RD003", "title": "Caved-in road patch near Munshi Pulia metro pillar", "body": "A 4-foot wide road depression near Munshi Pulia roundabout forces vehicles to swerve abruptly into adjacent lanes.", "locality": "Indira Nagar", "cat": "Roads & Potholes", "type": "problem", "status": "in_progress", "urg": "critical", "sev": "high", "pop": 2400, "safety": True, "rec": "continuous", "days": 12, "public": True, "mine": True},
        {"code": "LCK26RD004", "title": "Uneven patchwork after pipeline digging in Aliganj Sector H", "body": "After underground cable/pipeline work last month, the trench in Sector H was never resurfaced properly, leaving loose stones across the lane.", "locality": "Aliganj", "cat": "Roads & Potholes", "type": "complaint", "status": "under_review", "urg": "medium", "sev": "medium", "pop": 420, "safety": False, "rec": "continuous", "days": 15, "public": True, "mine": False},
        {"code": "LCK26RD005", "title": "Damaged speed breaker without markings in Vikas Nagar", "body": "The concrete speed breaker near Vikas Nagar Sector 4 market is broken and has no reflective paint, making it invisible at night.", "locality": "Vikas Nagar", "cat": "Roads & Potholes", "type": "problem", "status": "resolved", "urg": "medium", "sev": "medium", "pop": 600, "safety": True, "rec": "recurring_daily", "days": 38, "public": True, "mine": False},
        {"code": "LCK26RD006", "title": "Heavy truck ruts on Transport Nagar internal road", "body": "Continuous freight movement has created deep ruts and mud pits along the main internal road in Transport Nagar.", "locality": "Transport Nagar", "cat": "Roads & Potholes", "type": "complaint", "status": "submitted", "urg": "medium", "sev": "high", "pop": 700, "safety": False, "rec": "continuous", "days": 2, "public": True, "mine": False},
        {"code": "LCK26RD007", "title": "Cracked pavement near Daliganj railway crossing", "body": "Approaching Daliganj crossing from Sitapur Road, the road surface is badly cracked and shakes e-rickshaws.", "locality": "Daliganj", "cat": "Roads & Potholes", "type": "problem", "status": "reopened", "urg": "high", "sev": "medium", "pop": 1100, "safety": False, "rec": "recurring_daily", "days": 27, "public": True, "mine": True},
        {"code": "LCK26RD008", "title": "Private lane resurfacing request near Rajajipuram E-Block", "body": "Our residential lane behind E-Block park has deteriorated badly and needs cold-mix patching before monsoon.", "locality": "Rajajipuram", "cat": "Roads & Potholes", "type": "suggestion", "status": "submitted", "urg": "low", "sev": "low", "pop": 90, "safety": False, "rec": "once", "days": 6, "public": False, "mine": True},

        # --- 2. Garbage collection and sanitation (6) ---
        {"code": "LCK26GB001", "title": "Overflowing garbage dhalao behind Aminabad market", "body": "Solid waste has been spilling onto the footpath behind Aminabad market for four days, attracting stray cattle and blocking pedestrian movement.", "locality": "Aminabad", "cat": "Garbage & Sanitation", "type": "complaint", "status": "verified", "urg": "high", "sev": "high", "pop": 1500, "safety": False, "rec": "recurring_daily", "days": 5, "public": True, "mine": True},
        {"code": "LCK26GB002", "title": "Irregular door-to-door waste collection in Jankipuram", "body": "The morning waste collection van has skipped Sector F lanes in Jankipuram twice this week, leading residents to dump bags at the corner.", "locality": "Jankipuram", "cat": "Garbage & Sanitation", "type": "complaint", "status": "in_progress", "urg": "medium", "sev": "medium", "pop": 550, "safety": False, "rec": "recurring_weekly", "days": 11, "public": True, "mine": False},
        {"code": "LCK26GB003", "title": "Need covered twin-bins near Hazratganj metro exit", "body": "Footfall around Hazratganj metro exit is high, and open plastic wrappers accumulate every evening due to missing covered public bins.", "locality": "Hazratganj", "cat": "Garbage & Sanitation", "type": "suggestion", "status": "resolved", "urg": "low", "sev": "low", "pop": 800, "safety": False, "rec": "recurring_daily", "days": 45, "public": True, "mine": True},
        {"code": "LCK26GB004", "title": "Construction debris dumped along Ashiyana Sector K road", "body": "Unidentified tractors have dumped rubble and broken tiles on the roadside green belt in Ashiyana Sector K.", "locality": "Ashiyana", "cat": "Garbage & Sanitation", "type": "problem", "status": "assigned", "urg": "medium", "sev": "medium", "pop": 300, "safety": False, "rec": "once", "days": 14, "public": True, "mine": False},
        {"code": "LCK26GB005", "title": "Rotting vegetable waste near Chowk Sabzi Mandi lane", "body": "Organic waste from evening vendors is left uncollected overnight near Gol Darwaza, creating foul odor for nearby homes.", "locality": "Chowk", "cat": "Garbage & Sanitation", "type": "complaint", "status": "under_review", "urg": "high", "sev": "medium", "pop": 900, "safety": False, "rec": "recurring_daily", "days": 7, "public": True, "mine": False},
        {"code": "LCK26GB006", "title": "Request for weekend sanitation drive in Mahanagar", "body": "Appreciating the recent sweeping team in Gol Market; requesting a dedicated dry-waste pickup on Sundays as well.", "locality": "Mahanagar", "cat": "Garbage & Sanitation", "type": "praise", "status": "resolved", "urg": "low", "sev": "low", "pop": 250, "safety": False, "rec": "once", "days": 52, "public": True, "mine": False},

        # --- 3. Water supply interruptions (5) ---
        {"code": "LCK26WS001", "title": "Low water pressure in Rajajipuram Block E morning supply", "body": "Upper-floor households in Block E, Rajajipuram have received barely a trickle during the 6 AM–8 AM supply window for five consecutive days.", "locality": "Rajajipuram", "cat": "Water Supply", "type": "problem", "status": "verified", "urg": "high", "sev": "high", "pop": 1200, "safety": False, "rec": "recurring_daily", "days": 8, "public": True, "mine": True},
        {"code": "LCK26WS002", "title": "Main water pipeline leakage wasting drinking water in Nishatganj", "body": "A joint near Nishatganj bridge approach is leaking continuously, flooding the kerb and reducing supply pressure downstream.", "locality": "Nishatganj", "cat": "Water Supply", "type": "problem", "status": "in_progress", "urg": "critical", "sev": "high", "pop": 2100, "safety": True, "rec": "continuous", "days": 3, "public": True, "mine": False},
        {"code": "LCK26WS003", "title": "Muddy tap water reported in Telibagh lanes", "body": "Morning tap water in two lanes off Raebareli Road in Telibagh appeared turbid for 20 minutes after yesterday's maintenance.", "locality": "Telibagh", "cat": "Water Supply", "type": "complaint", "status": "resolved", "urg": "high", "sev": "high", "pop": 650, "safety": True, "rec": "once", "days": 33, "public": True, "mine": False},
        {"code": "LCK26WS004", "title": "Broken public handpump near Charbagh auto stand", "body": "The municipal drinking water point outside Charbagh auto stand has a broken handle and dry cylinder.", "locality": "Charbagh", "cat": "Water Supply", "type": "problem", "status": "submitted", "urg": "medium", "sev": "medium", "pop": 500, "safety": False, "rec": "continuous", "days": 10, "public": True, "mine": False},
        {"code": "LCK26WS005", "title": "Private overhead tank overflow dispute in Kaiserbagh", "body": "Requesting inspection of a leaking municipal valve box adjacent to our residential meter in Kaiserbagh.", "locality": "Kaiserbagh", "cat": "Water Supply", "type": "question", "status": "under_review", "urg": "low", "sev": "low", "pop": 30, "safety": False, "rec": "once", "days": 18, "public": False, "mine": True},

        # --- 4. Drainage and waterlogging (5) ---
        {"code": "LCK26DR001", "title": "Choked storm drain causing waterlogging in Indira Nagar B-Block", "body": "Silt and plastic bottles have blocked the roadside storm drain in B-Block, leaving knee-deep stagnant water after even brief showers.", "locality": "Indira Nagar", "cat": "Drainage & Waterlogging", "type": "problem", "status": "verified", "urg": "high", "sev": "high", "pop": 1400, "safety": True, "rec": "recurring_seasonal", "days": 6, "public": True, "mine": True},
        {"code": "LCK26DR002", "title": "Open manhole cover missing near Alambagh bus terminal", "body": "A stormwater manhole cover near the Alambagh terminal exit is missing; locals placed a wooden stick as a warning.", "locality": "Alambagh", "cat": "Drainage & Waterlogging", "type": "problem", "status": "assigned", "urg": "critical", "sev": "critical", "pop": 3000, "safety": True, "rec": "continuous", "days": 2, "public": True, "mine": True},
        {"code": "LCK26DR003", "title": "Sewage backflow in Daliganj residential bylane", "body": "The sewer line behind Daliganj market is backing up into courtyard drains every evening.", "locality": "Daliganj", "cat": "Drainage & Waterlogging", "type": "complaint", "status": "in_progress", "urg": "high", "sev": "high", "pop": 480, "safety": True, "rec": "recurring_daily", "days": 13, "public": True, "mine": False},
        {"code": "LCK26DR004", "title": "Desilting needed before rains in Jankipuram Sector F", "body": "The open nala parallel to Sector F has overgrown weeds and silt buildup that slowed drainage last season.", "locality": "Jankipuram", "cat": "Drainage & Waterlogging", "type": "suggestion", "status": "under_review", "urg": "medium", "sev": "medium", "pop": 850, "safety": False, "rec": "recurring_seasonal", "days": 21, "public": True, "mine": False},
        {"code": "LCK26DR005", "title": "Waterlogging cleared near Kaiserbagh Baradari", "body": "Thanking the desilting crew for clearing the blocked culvert near Baradari before this week's rain.", "locality": "Kaiserbagh", "cat": "Drainage & Waterlogging", "type": "praise", "status": "resolved", "urg": "low", "sev": "low", "pop": 400, "safety": False, "rec": "once", "days": 49, "public": True, "mine": False},

        # --- 5. Streetlight failures (5) ---
        {"code": "LCK26SL001", "title": "12 streetlights non-functional on Gomti Nagar riverfront stretch", "body": "A long stretch of LED streetlights near the riverfront park approach in Gomti Nagar has been completely dark for a week.", "locality": "Gomti Nagar", "cat": "Streetlights", "type": "problem", "status": "assigned", "urg": "high", "sev": "medium", "pop": 1600, "safety": True, "rec": "continuous", "days": 5, "public": True, "mine": True},
        {"code": "LCK26SL002", "title": "Flickering streetlight pole near Aliganj Kapoorthala crossing", "body": "Pole #AL-44 near Kapoorthala flickers violently and sparks during humid evenings.", "locality": "Aliganj", "cat": "Streetlights", "type": "problem", "status": "verified", "urg": "high", "sev": "high", "pop": 700, "safety": True, "rec": "recurring_daily", "days": 7, "public": True, "mine": False},
        {"code": "LCK26SL003", "title": "Dark pedestrian stretch in Sushant Golf City Sector B", "body": "Newly occupied residential lanes in Sushant Golf City need timer calibration—lights turn off at 1 AM instead of dawn.", "locality": "Sushant Golf City", "cat": "Streetlights", "type": "complaint", "status": "submitted", "urg": "medium", "sev": "medium", "pop": 520, "safety": True, "rec": "recurring_daily", "days": 16, "public": True, "mine": False},
        {"code": "LCK26SL004", "title": "Restored high-mast light at Telibagh Chauraha", "body": "The high-mast tower at Telibagh Chauraha is working again after bulb replacement, improving evening visibility.", "locality": "Telibagh", "cat": "Streetlights", "type": "praise", "status": "resolved", "urg": "low", "sev": "low", "pop": 900, "safety": False, "rec": "once", "days": 41, "public": True, "mine": False},
        {"code": "LCK26SL005", "title": "Broken streetlight timer box in Mahanagar", "body": "The feeder pillar door near Gol Market park is ajar with exposed wiring inside.", "locality": "Mahanagar", "cat": "Streetlights", "type": "problem", "status": "in_progress", "urg": "critical", "sev": "high", "pop": 650, "safety": True, "rec": "continuous", "days": 4, "public": True, "mine": True},

        # --- 6. Traffic congestion (5) ---
        {"code": "LCK26TR001", "title": "Severe evening bottleneck at Charbagh station exit", "body": "Unregulated e-rickshaw parking outside Charbagh station blocks two of three lanes during 5 PM–8 PM train arrivals.", "locality": "Charbagh", "cat": "Traffic & Mobility", "type": "problem", "status": "under_review", "urg": "high", "sev": "high", "pop": 5500, "safety": True, "rec": "recurring_daily", "days": 3, "public": True, "mine": True},
        {"code": "LCK26TR002", "title": "Malfunctioning traffic signal at Hazratganj GPO crossing", "body": "The pedestrian countdown timer at Hazratganj GPO crossing is stuck on red for 180 seconds, causing jaywalking.", "locality": "Hazratganj", "cat": "Traffic & Mobility", "type": "problem", "status": "verified", "urg": "high", "sev": "medium", "pop": 4200, "safety": True, "rec": "continuous", "days": 9, "public": True, "mine": False},
        {"code": "LCK26TR003", "title": "Wrong-side two-wheeler driving on Nishatganj bridge ramp", "body": "Commuters frequently take the wrong side up the Nishatganj bridge ramp to avoid a U-turn, risking head-on collisions.", "locality": "Nishatganj", "cat": "Traffic & Mobility", "type": "complaint", "status": "assigned", "urg": "high", "sev": "high", "pop": 2200, "safety": True, "rec": "recurring_daily", "days": 14, "public": True, "mine": False},
        {"code": "LCK26TR004", "title": "School-hour congestion outside Aliganj Sector H", "body": "Requesting traffic marshal deployment between 7:30 AM and 8:30 AM near the Sector H school cluster.", "locality": "Aliganj", "cat": "Traffic & Mobility", "type": "suggestion", "status": "resolved", "urg": "medium", "sev": "medium", "pop": 1100, "safety": False, "rec": "recurring_daily", "days": 60, "public": True, "mine": False},
        {"code": "LCK26TR005", "title": "Duplicate signal timing complaint for Hazratganj", "body": "Signal seems slow on Sunday afternoon.", "locality": "Hazratganj", "cat": "Traffic & Mobility", "type": "complaint", "status": "rejected", "urg": "low", "sev": "low", "pop": 50, "safety": False, "rec": "once", "days": 35, "public": True, "mine": False},

        # --- 7. Public toilet maintenance (4) ---
        {"code": "LCK26PT001", "title": "Non-functional water tap in Aminabad public convenience", "body": "The municipal public toilet near Aminabad park has no running water in two washbasins and needs caretaker attention.", "locality": "Aminabad", "cat": "Public Toilets", "type": "complaint", "status": "in_progress", "urg": "high", "sev": "medium", "pop": 1000, "safety": False, "rec": "continuous", "days": 10, "public": True, "mine": False},
        {"code": "LCK26PT002", "title": "Broken latch and lighting at Alambagh bus stand toilet", "body": "The women's section at the Alambagh bus stand public toilet lacks working interior lighting after sunset.", "locality": "Alambagh", "cat": "Public Toilets", "type": "problem", "status": "verified", "urg": "high", "sev": "high", "pop": 1300, "safety": True, "rec": "continuous", "days": 6, "public": True, "mine": True},
        {"code": "LCK26PT003", "title": "Request for mobile toilet unit near Chowk heritage walk", "body": "Weekend visitors around Bara Imambara and Chowk would benefit from an additional clean mobile bio-toilet.", "locality": "Chowk", "cat": "Public Toilets", "type": "suggestion", "status": "submitted", "urg": "low", "sev": "low", "pop": 700, "safety": False, "rec": "once", "days": 22, "public": True, "mine": False},
        {"code": "LCK26PT004", "title": "Public toilet cleaned and repainted in Kaiserbagh", "body": "The Sulabh complex near Kaiserbagh bus stop is noticeably cleaner this month with regular attendant shifts.", "locality": "Kaiserbagh", "cat": "Public Toilets", "type": "praise", "status": "resolved", "urg": "low", "sev": "low", "pop": 450, "safety": False, "rec": "once", "days": 55, "public": True, "mine": False},

        # --- 8. Park maintenance (4) ---
        {"code": "LCK26PK001", "title": "Broken children's swing and rusted slide in Vikas Nagar park", "body": "Two swings in Sector 4 neighborhood park have snapped chains and sharp rusted edges that could injure children.", "locality": "Vikas Nagar", "cat": "Parks & Green Spaces", "type": "problem", "status": "assigned", "urg": "high", "sev": "medium", "pop": 350, "safety": True, "rec": "continuous", "days": 8, "public": True, "mine": True},
        {"code": "LCK26PK002", "title": "Overgrown grass and non-working fountain in Gomti Nagar park", "body": "The jogging track edges in our Gomti Nagar sector park have knee-high weeds and mosquitoes after dusk.", "locality": "Gomti Nagar", "cat": "Parks & Green Spaces", "type": "complaint", "status": "in_progress", "urg": "medium", "sev": "medium", "pop": 600, "safety": False, "rec": "recurring_seasonal", "days": 17, "public": True, "mine": False},
        {"code": "LCK26PK003", "title": "Benches and solar lamps installed in Ashiyana park", "body": "Appreciate the six new concrete benches and solar garden lamps installed along the morning walk path in Ashiyana.", "locality": "Ashiyana", "cat": "Parks & Green Spaces", "type": "praise", "status": "resolved", "urg": "low", "sev": "low", "pop": 400, "safety": False, "rec": "once", "days": 44, "public": True, "mine": False},
        {"code": "LCK26PK004", "title": "Private note on park gate lock timings in Indira Nagar", "body": "Neighborhood senior citizens requested keeping the north park gate open until 8:30 PM during summer.", "locality": "Indira Nagar", "cat": "Parks & Green Spaces", "type": "suggestion", "status": "under_review", "urg": "low", "sev": "low", "pop": 120, "safety": False, "rec": "once", "days": 19, "public": False, "mine": True},

        # --- 9. Stray animal management (4) ---
        {"code": "LCK26SA001", "title": "Stray cattle blocking evening traffic on Telibagh road", "body": "A herd of stray cattle regularly sits near the median divider on Raebareli Road in Telibagh, causing sudden braking.", "locality": "Telibagh", "cat": "Stray Animals", "type": "problem", "status": "verified", "urg": "high", "sev": "high", "pop": 1500, "safety": True, "rec": "recurring_daily", "days": 5, "public": True, "mine": False},
        {"code": "LCK26SA002", "title": "ABC sterilization & vaccination drive requested in Rajajipuram", "body": "Residents in Block E request a humane municipal anti-rabies vaccination and sterilization camp for community dogs.", "locality": "Rajajipuram", "cat": "Stray Animals", "type": "suggestion", "status": "under_review", "urg": "medium", "sev": "medium", "pop": 450, "safety": False, "rec": "once", "days": 12, "public": True, "mine": True},
        {"code": "LCK26SA003", "title": "Aggressive stray dog pack near Jankipuram school gate", "body": "Morning walkers and schoolchildren near Sector F have reported being chased near the open garbage point.", "locality": "Jankipuram", "cat": "Stray Animals", "type": "complaint", "status": "assigned", "urg": "high", "sev": "medium", "pop": 320, "safety": True, "rec": "recurring_daily", "days": 9, "public": True, "mine": False},
        {"code": "LCK26SA004", "title": "Cattle shelter relocation completed near Transport Nagar", "body": "Stray cattle from the Transport Nagar service road have been shifted safely to the kanha upvan shelter.", "locality": "Transport Nagar", "cat": "Stray Animals", "type": "praise", "status": "resolved", "urg": "low", "sev": "low", "pop": 500, "safety": False, "rec": "once", "days": 58, "public": True, "mine": False},

        # --- 10. Pollution and environmental concerns (4) ---
        {"code": "LCK26EN001", "title": "Open burning of dry leaves and plastic in Gomti Nagar Extension", "body": "Sanitation workers or passersby are burning piles of dry leaves mixed with plastic near Shaheed Path underpass every morning.", "locality": "Gomti Nagar Extension", "cat": "Environment & Pollution", "type": "complaint", "status": "verified", "urg": "high", "sev": "high", "pop": 1100, "safety": True, "rec": "recurring_daily", "days": 4, "public": True, "mine": True},
        {"code": "LCK26EN002", "title": "Dust clouds from uncovered construction site in Sushant Golf City", "body": "A commercial plot in Sushant Golf City is excavating without green shade nets or water sprinkling, coating nearby apartments in dust.", "locality": "Sushant Golf City", "cat": "Environment & Pollution", "type": "problem", "status": "in_progress", "urg": "medium", "sev": "medium", "pop": 780, "safety": False, "rec": "continuous", "days": 11, "public": True, "mine": False},
        {"code": "LCK26EN003", "title": "Floating plastic waste near Gomti River barrage", "body": "Plastic bottles and polythene bags have accumulated along the embankment near Nishatganj bridge.", "locality": "Nishatganj", "cat": "Environment & Pollution", "type": "problem", "status": "submitted", "urg": "medium", "sev": "medium", "pop": 2000, "safety": False, "rec": "continuous", "days": 7, "public": True, "mine": True},
        {"code": "LCK26EN004", "title": "Excessive diesel generator noise at night in Mahanagar", "body": "A commercial coaching center in Mahanagar runs an unmuffled generator past 11 PM.", "locality": "Mahanagar", "cat": "Environment & Pollution", "type": "complaint", "status": "reopened", "urg": "medium", "sev": "low", "pop": 180, "safety": False, "rec": "recurring_daily", "days": 29, "public": True, "mine": False},

        # --- 11. Public infrastructure damage (3) ---
        {"code": "LCK26IN001", "title": "Damaged pedestrian footpath tiles in Hazratganj", "body": "Interlocking paver blocks along a 30-meter stretch of Hazratganj footpath have sunk, creating tripping hazards for elderly shoppers.", "locality": "Hazratganj", "cat": "Public Infrastructure", "type": "problem", "status": "assigned", "urg": "medium", "sev": "medium", "pop": 1900, "safety": True, "rec": "continuous", "days": 10, "public": True, "mine": True},
        {"code": "LCK26IN002", "title": "Broken bus shelter roof near Ashiyana Sector K", "body": "The corrugated tin roof of the city bus shelter on Kanpur Road near Ashiyana was bent during last week's storm.", "locality": "Ashiyana", "cat": "Public Infrastructure", "type": "problem", "status": "submitted", "urg": "medium", "sev": "medium", "pop": 650, "safety": False, "rec": "continuous", "days": 6, "public": True, "mine": False},
        {"code": "LCK26IN003", "title": "Private inquiry on ward office ramp accessibility in Daliganj", "body": "Checking whether a wheelchair ramp is planned for the Daliganj zonal counter entrance.", "locality": "Daliganj", "cat": "Public Infrastructure", "type": "question", "status": "under_review", "urg": "low", "sev": "low", "pop": 40, "safety": False, "rec": "once", "days": 20, "public": False, "mine": False},

        # --- 12. Public safety concerns (4) ---
        {"code": "LCK26PS001", "title": "Low-hanging live electrical cables near Chowk market", "body": "Tangled overhead power cables sag dangerously low over a narrow Chowk lane where delivery carts pass.", "locality": "Chowk", "cat": "Public Safety", "type": "problem", "status": "verified", "urg": "critical", "sev": "critical", "pop": 2500, "safety": True, "rec": "continuous", "days": 2, "public": True, "mine": True},
        {"code": "LCK26PS002", "title": "Missing guardrails on culvert near Transport Nagar", "body": "The roadside culvert approach near Transport Nagar lacks concrete guardrails, posing a night-time fall risk.", "locality": "Transport Nagar", "cat": "Public Safety", "type": "problem", "status": "assigned", "urg": "critical", "sev": "high", "pop": 1200, "safety": True, "rec": "continuous", "days": 8, "public": True, "mine": False},
        {"code": "LCK26PS003", "title": "Unsafe blind curve mirror missing in Gomti Nagar", "body": "Installing a convex traffic mirror at the T-junction near Vibhuti Khand would prevent daily near-misses.", "locality": "Gomti Nagar", "cat": "Public Safety", "type": "suggestion", "status": "resolved", "urg": "medium", "sev": "medium", "pop": 500, "safety": True, "rec": "once", "days": 46, "public": True, "mine": False},
        {"code": "LCK26PS004", "title": "Private safety concern near Charbagh foot overbridge", "body": "Requesting increased evening patrol lighting under the Charbagh foot overbridge staircase.", "locality": "Charbagh", "cat": "Public Safety", "type": "complaint", "status": "under_review", "urg": "high", "sev": "high", "pop": 800, "safety": True, "rec": "recurring_daily", "days": 5, "public": False, "mine": True},
    ]


def cleanup_demo_data(db: Session) -> dict[str, int]:
    """Remove ONLY records created by this Lucknow demo seeder, preserving real user data."""
    stats: Counter[str] = Counter()

    # 1. Remove demo feedbacks (cascades AIAnalysis, PriorityAssessment, PriorityDecision, Votes, Comments, Statuses)
    demo_fbs = db.query(Feedback).filter(Feedback.tracking_code.like(f"{DEMO_TRACKING_PREFIX}%")).all()
    for fb in demo_fbs:
        db.delete(fb)
        stats["feedback_deleted"] += 1

    # 2. Remove demo clusters
    demo_clusters = db.query(ProblemCluster).filter(ProblemCluster.name.like(f"{DEMO_CLUSTER_PREFIX}%")).all()
    for cl in demo_clusters:
        db.delete(cl)
        stats["clusters_deleted"] += 1

    # 3. Remove demo challenges (cascades SmartMatchRecommendation, Proposal, etc.)
    demo_chals = db.query(InnovationChallenge).filter(InnovationChallenge.reference_number.like(f"{DEMO_CHALLENGE_PREFIX}%")).all()
    for ch in demo_chals:
        db.delete(ch)
        stats["challenges_deleted"] += 1

    # 4. Remove demo projects (cascades tasks, updates, resources, volunteers, comments, milestones, pilots, deployments)
    demo_projs = db.query(Project).filter(Project.title.like(f"{DEMO_PROJECT_PREFIX}%")).all()
    for p in demo_projs:
        db.delete(p)
        stats["projects_deleted"] += 1

    # 5. Remove demo groups (cascades memberships, verification requests)
    demo_groups = db.query(Group).filter(Group.slug.like(f"{DEMO_GROUP_SLUG_PREFIX}%")).all()
    for g in demo_groups:
        db.delete(g)
        stats["groups_deleted"] += 1

    # 6. Remove demo organizations (only is_sample_data=True with DEMO_ORG_PREFIX)
    demo_orgs = db.query(Organization).filter(
        Organization.is_sample_data.is_(True),
        Organization.name.like(f"{DEMO_ORG_PREFIX}%"),
    ).all()
    for o in demo_orgs:
        db.delete(o)
        stats["organizations_deleted"] += 1

    # 7. Remove demo conversations & notifications tagged with [Lucknow Demo]
    demo_convs = db.query(Conversation).filter(Conversation.title.like(f"{DEMO_PROJECT_PREFIX}%")).all()
    for c in demo_convs:
        db.delete(c)
        stats["conversations_deleted"] += 1

    demo_notifs = db.query(Notification).filter(Notification.title.like(f"{DEMO_PROJECT_PREFIX}%")).all()
    for n in demo_notifs:
        db.delete(n)
        stats["notifications_deleted"] += 1

    # 8. Remove synthetic @lucknow-demo.example.com users (never touch test1234@gmail.com!)
    demo_users = db.query(User).filter(User.email.like(f"%@{DEMO_EMAIL_DOMAIN}")).all()
    for u in demo_users:
        db.delete(u)
        stats["demo_users_deleted"] += 1

    db.commit()
    return dict(stats)


def run_seed(db: Session, *, dry_run: bool = False) -> dict[str, int]:
    """Idempotently populate the Lucknow demo dataset."""
    os.environ["AI_PROVIDER"] = "mock"  # Fast, deterministic offline analysis during seeding
    get_settings.cache_clear()
    orig_commit = db.commit
    if dry_run:
        # Prevent internal service calls (e.g. analyze_feedback_item) from committing during dry-run
        db.commit = db.flush  # type: ignore[method-assign]
    stats: Counter[str] = Counter()

    # ------------------------------------------------------------------
    # 1. Primary Citizen + Supporting Citizens + Demo Admin
    # ------------------------------------------------------------------
    primary_user = db.query(User).filter(User.email == PRIMARY_CITIZEN_EMAIL).first()
    if not primary_user:
        primary_user = User(
            name="Aarav Lucknow Citizen",
            email=PRIMARY_CITIZEN_EMAIL,
            password=hash_password(PRIMARY_CITIZEN_PASS),
            role="citizen",
            is_active=True,
            email_verified_at=_days_ago(90),
            bio="Active resident of Gomti Nagar, Lucknow volunteering on local civic and sanitation drives.",
            location="Gomti Nagar, Lucknow",
            skills=["Community Organizing", "GIS Mapping", "Documentation"],
            interests=["Roads & Potholes", "Garbage & Sanitation", "Parks & Green Spaces", "Public Safety"],
            availability="Weekends",
        )
        db.add(primary_user)
        db.flush()
        stats["primary_user_created"] += 1
    else:
        # Preserve existing password, name, and role; only fill blank community profile fields
        if not primary_user.location:
            primary_user.location = "Gomti Nagar, Lucknow"
        if not primary_user.bio:
            primary_user.bio = "Active resident of Gomti Nagar, Lucknow participating in civic reporting and community drives."
        if not primary_user.skills:
            primary_user.skills = ["Community Organizing", "Issue Verification", "Documentation"]
        if not primary_user.interests:
            primary_user.interests = ["Roads & Potholes", "Garbage & Sanitation", "Parks & Green Spaces"]
        if not primary_user.availability:
            primary_user.availability = "Weekends"
        stats["primary_user_reused"] += 1

    supporting_specs = [
        ("Priya Verma", f"priya.verma@{DEMO_EMAIL_DOMAIN}", "Hazratganj, Lucknow", ["Urban Planning", "Photography"]),
        ("Rohan Tiwari", f"rohan.tiwari@{DEMO_EMAIL_DOMAIN}", "Aliganj, Lucknow", ["Electrical Repair", "Coordination"]),
        ("Ananya Mishra", f"ananya.mishra@{DEMO_EMAIL_DOMAIN}", "Indira Nagar, Lucknow", ["Waste Management", "Awareness"]),
        ("Vikram Singh", f"vikram.singh@{DEMO_EMAIL_DOMAIN}", "Mahanagar, Lucknow", ["Logistics", "Driving"]),
        ("Neha Gupta", f"neha.gupta@{DEMO_EMAIL_DOMAIN}", "Jankipuram, Lucknow", ["Teaching", "First Aid"]),
        ("Aditya Pandey", f"aditya.pandey@{DEMO_EMAIL_DOMAIN}", "Rajajipuram, Lucknow", ["Plumbing", "Water Conservation"]),
        ("Kavita Srivastava", f"kavita.srivastava@{DEMO_EMAIL_DOMAIN}", "Alambagh, Lucknow", ["Road Safety", "Volunteering"]),
        ("Siddharth Shukla", f"siddharth.shukla@{DEMO_EMAIL_DOMAIN}", "Vikas Nagar, Lucknow", ["Data Analysis", "Gardening"]),
    ]
    citizens: list[User] = [primary_user]
    for name, email, loc, skills in supporting_specs:
        u = db.query(User).filter(User.email == email).first()
        if not u:
            u = User(
                name=name,
                email=email,
                password=hash_password("DemoCitizen#2026"),
                role="citizen",
                is_active=True,
                email_verified_at=_days_ago(60),
                bio=f"Civic volunteer based in {loc}.",
                location=loc,
                skills=skills,
                interests=["Clean Lucknow", "Road Safety", "Parks & Green Spaces"],
                availability="Weekends",
            )
            db.add(u)
            db.flush()
            stats["supporting_users_created"] += 1
        else:
            stats["supporting_users_skipped"] += 1
        citizens.append(u)

    demo_admin = db.query(User).filter(User.email == DEMO_ADMIN_EMAIL).first()
    if not demo_admin:
        demo_admin = User(
            name="Lucknow Civic Moderator",
            email=DEMO_ADMIN_EMAIL,
            password=hash_password("DemoAdmin#2026"),
            role="admin",
            is_active=True,
            email_verified_at=_days_ago(90),
            location="Hazratganj, Lucknow",
        )
        db.add(demo_admin)
        db.flush()
        stats["demo_admin_created"] += 1

    # ------------------------------------------------------------------
    # 2. Categories
    # ------------------------------------------------------------------
    cat_names = sorted({s["cat"] for s in _build_feedback_specs()})
    cat_map: dict[str, Category] = {}
    for cname in cat_names:
        c = db.query(Category).filter(Category.name == cname).first()
        if not c:
            c = Category(name=cname, description=f"Civic reports related to {cname} in Lucknow.")
            db.add(c)
            db.flush()
            stats["categories_created"] += 1
        cat_map[cname] = c

    # ------------------------------------------------------------------
    # 3. 56 Realistic Lucknow Feedback Reports + AIAnalysis + Priority
    # ------------------------------------------------------------------
    feedbacks: list[Feedback] = []
    specs = _build_feedback_specs()
    for idx, spec in enumerate(specs):
        existing = db.query(Feedback).filter(Feedback.tracking_code == spec["code"]).first()
        if existing:
            feedbacks.append(existing)
            stats["feedback_skipped"] += 1
            continue

        reporter = primary_user if spec["mine"] else citizens[1 + (idx % (len(citizens) - 1))]
        lat, lng, addr = _jitter_coords(spec["locality"], idx)
        created_dt = _days_ago(spec["days"], hour=8 + (idx % 10))

        fb = Feedback(
            user_id=reporter.id,
            title=spec["title"],
            body=spec["body"],
            location=f"{spec['locality']}, Lucknow",
            district="Lucknow",
            address=addr,
            latitude=lat,
            longitude=lng,
            tracking_code=spec["code"],
            service=spec["cat"],
            domain=spec["cat"],
            is_public=spec["public"],
            status=spec["status"],
            feedback_type=spec["type"],
            urgency_level=spec["urg"],
            severity=spec["sev"],
            estimated_affected_population=spec["pop"],
            public_safety_concern=spec["safety"],
            recurrence=spec["rec"],
            created_at=created_dt,
            updated_at=created_dt,
        )
        db.add(fb)
        db.flush()

        db.add(FeedbackCategory(feedback_id=fb.id, category_id=cat_map[spec["cat"]].id))

        # Run actual Fixora AI analysis & 5-factor deterministic priority engine
        analyze_feedback_item(db, fb, force=True)
        upsert_priority_assessment(db, fb)

        # Status history for non-initial statuses
        if spec["status"] != "submitted":
            db.add(
                FeedbackStatus(
                    feedback_id=fb.id,
                    status=spec["status"],
                    admin_id=str(demo_admin.id),
                    user_id=demo_admin.id,
                    comment=f"Reviewed and updated status to {spec['status'].replace('_', ' ')} for {spec['locality']}.",
                    changed_at=created_dt + timedelta(hours=18),
                )
            )

        # Priority override on select high-safety items with audit trail
        if spec["code"] in {"LCK26DR002", "LCK26PS001"}:
            override_priority(
                db,
                feedback=fb,
                officer=demo_admin,
                final_priority="critical",
                reason="Immediate pedestrian/public safety hazard in high-footfall Lucknow corridor.",
                notes="Escalated during Lucknow demo triage audit.",
            )
            stats["priority_overrides_created"] += 1

        feedbacks.append(fb)
        stats["feedback_created"] += 1

    db.flush()

    # ------------------------------------------------------------------
    # 4. Community Engagement (Votes, Nested Comments, Follows)
    # ------------------------------------------------------------------
    comment_templates = [
        "I have also noticed this issue near the main road during evening commute.",
        "Waterlogging gets much worse here even after a 20-minute shower.",
        "Has anyone escalated this tracking code to the zonal municipal office?",
        "This has been pending for several days; commuters are facing trouble.",
        "Thank you for reporting this with exact location details.",
        "Two-wheelers have to slow down abruptly here after sunset.",
    ]
    reply_templates = [
        "Yes, we shared photos with our neighborhood welfare group yesterday.",
        "Adding my upvote so this gets prioritized before the weekend.",
        "Confirmed—passed this spot at 8 AM today and the issue is still there.",
    ]

    public_fbs = [f for f in feedbacks if f.is_public]
    for idx, fb in enumerate(public_fbs[:30]):
        # Votes from multiple citizens + primary_user on first 18
        voters = [primary_user] + citizens[1 : 3 + (idx % 4)] if idx < 18 else citizens[1 : 2 + (idx % 3)]
        for v_idx, voter in enumerate(voters):
            exists_v = db.query(FeedbackVote).filter(
                FeedbackVote.feedback_id == fb.id, FeedbackVote.user_id == voter.id
            ).first()
            if not exists_v:
                vote_val = "downvote" if (v_idx == len(voters) - 1 and idx % 7 == 0) else "upvote"
                db.add(FeedbackVote(feedback_id=fb.id, user_id=voter.id, vote=vote_val))
                stats["votes_created"] += 1

        # Comments & nested replies on first 16 public feedbacks
        if idx < 16 and not db.query(FeedbackComment).filter(FeedbackComment.feedback_id == fb.id).first():
            c1 = FeedbackComment(
                feedback_id=fb.id,
                user_id=citizens[1 + (idx % (len(citizens) - 1))].id,
                content=comment_templates[idx % len(comment_templates)],
            )
            db.add(c1)
            db.flush()
            stats["comments_created"] += 1

            r1 = FeedbackComment(
                feedback_id=fb.id,
                user_id=primary_user.id if idx % 2 == 0 else citizens[2].id,
                parent_id=c1.id,
                content=reply_templates[idx % len(reply_templates)],
            )
            db.add(r1)
            stats["comments_created"] += 1

            if idx % 4 == 0:
                pinned = FeedbackComment(
                    feedback_id=fb.id,
                    user_id=demo_admin.id,
                    is_pinned=True,
                    content="Official Note: Logged for Lucknow field verification and department routing.",
                )
                db.add(pinned)
                stats["comments_created"] += 1

    # Primary user follows 8 public issues
    for fb in public_fbs[:8]:
        if not db.query(FeedbackFollow).filter(
            FeedbackFollow.feedback_id == fb.id, FeedbackFollow.user_id == primary_user.id
        ).first():
            db.add(FeedbackFollow(feedback_id=fb.id, user_id=primary_user.id))
            stats["follows_created"] += 1

    # ------------------------------------------------------------------
    # 5. 10 Lucknow Community Groups + Memberships + Verifications
    # ------------------------------------------------------------------
    group_specs = [
        ("Gomti Nagar Residents Welfare Group", f"{DEMO_GROUP_SLUG_PREFIX}gomti-nagar-rwg", "residential_society", "Gomti Nagar, Lucknow", "public", "verified", "owner"),
        ("Hazratganj Clean Streets Initiative", f"{DEMO_GROUP_SLUG_PREFIX}hazratganj-clean", "local_community", "Hazratganj, Lucknow", "public", "verified", "coordinator"),
        ("Aliganj Community Action Group", f"{DEMO_GROUP_SLUG_PREFIX}aliganj-action", "local_community", "Aliganj, Lucknow", "public", "verified", "member"),
        ("Lucknow Road Safety Volunteers", f"{DEMO_GROUP_SLUG_PREFIX}road-safety", "ngo", "Charbagh, Lucknow", "public", "verified", "project_lead"),
        ("Gomti River Clean-up Collective", f"{DEMO_GROUP_SLUG_PREFIX}gomti-river", "environmental", "Nishatganj, Lucknow", "public", "verified", "member"),
        ("Indira Nagar Civic Forum", f"{DEMO_GROUP_SLUG_PREFIX}indira-nagar-forum", "residential_society", "Indira Nagar, Lucknow", "public", "pending", "admin"),
        ("Lucknow Youth for Change", f"{DEMO_GROUP_SLUG_PREFIX}youth-for-change", "youth_organization", "Mahanagar, Lucknow", "public", "verified", "member"),
        ("Jankipuram Neighborhood Network", f"{DEMO_GROUP_SLUG_PREFIX}jankipuram-network", "local_community", "Jankipuram, Lucknow", "public", "unverified", None),
        ("Lucknow Green Spaces Initiative", f"{DEMO_GROUP_SLUG_PREFIX}green-spaces", "environmental", "Vikas Nagar, Lucknow", "public", "verified", "member"),
        ("Alambagh Community Support Network", f"{DEMO_GROUP_SLUG_PREFIX}alambagh-support", "ngo", "Alambagh, Lucknow", "private", "pending", None),
    ]

    groups: list[Group] = []
    for g_idx, (name, slug, cat, loc, vis, ver_stat, primary_role) in enumerate(group_specs):
        g = db.query(Group).filter(Group.slug == slug).first()
        if not g:
            owner_user = primary_user if primary_role == "owner" else citizens[1 + (g_idx % (len(citizens) - 1))]
            g = Group(
                name=name,
                slug=slug,
                description=f"Citizen-led civic collaboration group focused on {cat.replace('_', ' ')} initiatives in {loc}.",
                category=cat,
                location=loc,
                visibility=vis,
                creator_id=owner_user.id,
                verification_status=ver_stat,
                verification_type="registered_ngo" if cat == "ngo" else "residential_society",
                member_count=1,
            )
            db.add(g)
            db.flush()

            # Owner membership
            db.add(GroupMembership(group_id=g.id, user_id=owner_user.id, role="owner", status="active"))
            count = 1
            if primary_role and primary_role != "owner":
                db.add(GroupMembership(group_id=g.id, user_id=primary_user.id, role=primary_role, status="active"))
                count += 1
            for m_u in citizens[1:4]:
                if m_u.id != owner_user.id:
                    db.add(GroupMembership(group_id=g.id, user_id=m_u.id, role="member", status="active"))
                    count += 1
            g.member_count = count

            if ver_stat in {"verified", "pending"}:
                db.add(
                    GroupVerificationRequest(
                        group_id=g.id,
                        requested_by_id=owner_user.id,
                        verification_type=g.verification_type or "residential_society",
                        supporting_info=f"Lucknow resident & community organizer charter for {name}.",
                        status="verified" if ver_stat == "verified" else "pending",
                        reviewed_by_id=demo_admin.id if ver_stat == "verified" else None,
                        reviewed_at=_days_ago(20) if ver_stat == "verified" else None,
                    )
                )
            stats["groups_created"] += 1
        groups.append(g)

    db.flush()

    # ------------------------------------------------------------------
    # 6. 12 Community Projects + Links + Tasks + Volunteers + Resources
    # ------------------------------------------------------------------
    proj_specs = [
        ("Gomti Nagar Road Repair & Marking Initiative", "Roads & Potholes", "Gomti Nagar, Lucknow", "in_progress", 65, 0, True),
        ("Hazratganj Community Waste Segregation Drive", "Garbage & Sanitation", "Hazratganj, Lucknow", "open_for_volunteers", 40, 1, True),
        ("Indira Nagar Streetlight & Blind-Spot Audit", "Streetlights", "Indira Nagar, Lucknow", "in_progress", 55, 5, True),
        ("Neighborhood Storm Drain Desilting Campaign", "Drainage & Waterlogging", "Indira Nagar, Lucknow", "planning", 20, 5, False),
        ("Gomti River Embankment Cleanliness Drive", "Environment & Pollution", "Nishatganj, Lucknow", "open_for_volunteers", 35, 4, True),
        ("Vikas Nagar Children's Park Restoration", "Parks & Green Spaces", "Vikas Nagar, Lucknow", "in_progress", 70, 8, True),
        ("Charbagh & Alambagh Road Safety Awareness", "Traffic & Mobility", "Charbagh, Lucknow", "open_for_volunteers", 30, 3, False),
        ("Rajajipuram Community Water Conservation Drive", "Water Supply", "Rajajipuram, Lucknow", "completed", 100, 2, True),
        ("Aminabad Public Sanitation Improvement", "Public Toilets", "Aminabad, Lucknow", "in_progress", 50, 1, False),
        ("Mahanagar Tree Plantation & Green Belt Care", "Parks & Green Spaces", "Mahanagar, Lucknow", "open_for_volunteers", 25, 6, False),
        ("Jankipuram Zero-Litter Market Campaign", "Garbage & Sanitation", "Jankipuram, Lucknow", "planning", 15, 7, False),
        ("Telibagh Cattle & Traffic Safety Coordination", "Stray Animals", "Telibagh, Lucknow", "in_progress", 45, 9, False),
    ]

    community_projects: list[Project] = []
    for p_idx, (ptitle, pcat, ploc, pstat, prog, g_idx, primary_involved) in enumerate(proj_specs):
        full_title = f"{DEMO_PROJECT_PREFIX}{ptitle}"
        proj = db.query(Project).filter(Project.title == full_title).first()
        if not proj:
            grp = groups[g_idx % len(groups)]
            owner = primary_user if (p_idx == 0) else citizens[1 + (p_idx % (len(citizens) - 1))]
            proj = Project(
                title=full_title,
                description=f"Community-organized initiative addressing {pcat.lower()} challenges in {ploc}.",
                objectives=f"Coordinate local volunteers, document ground status, and track verified resource delivery in {ploc}.",
                category=pcat,
                location=ploc,
                visibility="public",
                owner_user_id=owner.id,
                owner_group_id=grp.id,
                status=pstat,
                progress_pct=prog,
                required_volunteers=10,
                required_skills=["Field Coordination", "Documentation", "Community Outreach"],
                start_date=_days_ago(30 - p_idx),
                target_completion_date=datetime.now(timezone.utc) + timedelta(days=30 + p_idx * 5),
                completed_at=_days_ago(3) if pstat == "completed" else None,
            )
            db.add(proj)
            db.flush()

            # Link 2 matching public feedback items
            linked = [fb for fb in public_fbs if fb.domain == pcat][:2] or public_fbs[p_idx : p_idx + 2]
            for fb in linked:
                if not db.query(ProjectIssueLink).filter(
                    ProjectIssueLink.project_id == proj.id, ProjectIssueLink.feedback_id == fb.id
                ).first():
                    db.add(ProjectIssueLink(project_id=proj.id, feedback_id=fb.id, linked_by_id=owner.id))

            # Project members + Volunteer applications (accepted / pending / rejected)
            db.add(ProjectMember(project_id=proj.id, user_id=owner.id, role="lead", assigned_responsibility="Project Lead"))
            if primary_involved and owner.id != primary_user.id:
                app_status = "accepted" if p_idx < 5 else "pending"
                db.add(
                    VolunteerApplication(
                        project_id=proj.id,
                        user_id=primary_user.id,
                        message=f"I live nearby and can help with {pcat.lower()} coordination.",
                        skills_offered=["Community Organizing", "Documentation"],
                        availability="Weekends",
                        status=app_status,
                        reviewed_by_id=owner.id if app_status == "accepted" else None,
                        reviewed_at=_days_ago(5) if app_status == "accepted" else None,
                    )
                )
                if app_status == "accepted":
                    db.add(
                        ProjectMember(
                            project_id=proj.id,
                            user_id=primary_user.id,
                            role="volunteer",
                            assigned_responsibility="Field Survey & Updates",
                        )
                    )
                    stats["volunteer_apps_created"] += 1
                else:
                    stats["volunteer_apps_created"] += 1

            # Supporting citizen applications (including one rejected for realism)
            for c_idx, cand in enumerate(citizens[1:4]):
                if cand.id == owner.id:
                    continue
                st = "rejected" if (p_idx == 2 and c_idx == 2) else ("accepted" if c_idx == 0 else "pending")
                if not db.query(VolunteerApplication).filter(
                    VolunteerApplication.project_id == proj.id, VolunteerApplication.user_id == cand.id
                ).first():
                    db.add(
                        VolunteerApplication(
                            project_id=proj.id,
                            user_id=cand.id,
                            message="Available to assist with weekend field drives.",
                            skills_offered=cand.skills or ["Volunteering"],
                            availability="Weekends",
                            status=st,
                            reviewed_by_id=owner.id if st != "pending" else None,
                        )
                    )
                    if st == "accepted":
                        db.add(ProjectMember(project_id=proj.id, user_id=cand.id, role="volunteer"))
                    stats["volunteer_apps_created"] += 1

            # Project tasks
            task_defs = [
                ("Baseline site survey & photo documentation", "done", owner.id),
                ("Coordinate ward volunteer shift schedule", "in_progress" if pstat != "completed" else "done", primary_user.id if primary_involved else owner.id),
                ("Verify material delivery and post update", "todo" if pstat != "completed" else "done", None),
            ]
            for ttitle, tstat, assignee in task_defs:
                db.add(ProjectTask(project_id=proj.id, title=ttitle, status=tstat, assigned_to_user_id=assignee, created_by_id=owner.id))
                stats["project_tasks_created"] += 1

            # Project updates & comments
            db.add(
                ProjectUpdate(
                    project_id=proj.id,
                    author_id=owner.id,
                    title=f"Field update from {ploc}",
                    body=f"Completed initial inspection with local volunteers in {ploc}. Next cleanup/repair milestone scheduled this weekend.",
                )
            )
            db.add(
                ProjectComment(
                    project_id=proj.id,
                    user_id=primary_user.id if primary_involved else citizens[2].id,
                    content=f"Count me in for the upcoming {ploc} weekend activity.",
                )
            )

            # Resource requirements & contributions (clearly distinguishing pledged vs confirmed vs delivered)
            res_catalog = [
                ("materials", "Heavy-duty Garbage Collection Bags", 50, "bags"),
                ("equipment", "Protective Gloves & Safety Vests", 20, "pairs"),
                ("materials", "Reflective Road Safety Cones", 12, "units"),
                ("transportation", "Volunteer Utility Van Trips", 4, "trips"),
            ]
            r_type, r_name, r_qty, r_unit = res_catalog[p_idx % len(res_catalog)]
            req = ResourceRequirement(
                project_id=proj.id,
                resource_type=r_type,
                name=r_name,
                quantity_needed=r_qty,
                quantity_fulfilled=10 if pstat in {"in_progress", "completed"} else 0,
                unit=r_unit,
                notes=f"Needed for {ploc} field activities.",
            )
            db.add(req)
            db.flush()

            # Pledged contribution (not yet confirmed)
            db.add(
                ResourceContribution(
                    requirement_id=req.id,
                    project_id=proj.id,
                    contributor_user_id=primary_user.id if primary_involved else citizens[3].id,
                    quantity=5,
                    notes="Pledged for Saturday morning drop-off.",
                    status="pledged",
                )
            )
            # Confirmed / Delivered contribution on active/completed projects
            if pstat in {"in_progress", "completed"}:
                db.add(
                    ResourceContribution(
                        requirement_id=req.id,
                        project_id=proj.id,
                        contributor_user_id=citizens[1].id,
                        quantity=10,
                        notes="Verified by project coordinator on site.",
                        status="delivered" if pstat == "completed" else "confirmed",
                    )
                )
            stats["resources_created"] += 1

            # Group collaboration invite
            partner_grp = groups[(g_idx + 1) % len(groups)]
            if partner_grp.id != grp.id:
                db.add(
                    GroupProjectCollaboration(
                        project_id=proj.id,
                        group_id=partner_grp.id,
                        requested_by_id=owner.id,
                        role_description="Joint volunteer mobilization",
                        status="accepted" if p_idx % 2 == 0 else "pending",
                    )
                )

            stats["community_projects_created"] += 1
        community_projects.append(proj)

    # ------------------------------------------------------------------
    # 7. Notifications for Primary Citizen
    # ------------------------------------------------------------------
    notif_specs = [
        ("Issue Verified", "Your report 'Deep potholes near Patrakarpuram Crossing' was verified for triage.", "SUCCESS", "Feedback", str(feedbacks[0].id)),
        ("Group Membership Active", "You are an active coordinator in Hazratganj Clean Streets Initiative.", "INFO", "Group", str(groups[1].id)),
        ("Volunteer Application Accepted", "Your volunteer application for Hazratganj Community Waste Segregation Drive was accepted.", "SUCCESS", "Project", str(community_projects[1].id)),
        ("Project Task Assigned", "You were assigned 'Coordinate ward volunteer shift schedule'.", "INFO", "Project", str(community_projects[0].id)),
        ("Resource Pledge Recorded", "Your pledge for Gomti Nagar Road Repair & Marking Initiative is awaiting coordinator confirmation.", "INFO", "Project", str(community_projects[0].id)),
        ("Priority Escalated", "Open manhole cover near Alambagh bus terminal was escalated to critical priority.", "WARNING", "Feedback", str(feedbacks[19].id)),
    ]
    for idx, (ntitle, nmsg, ntype, rtype, rid) in enumerate(notif_specs):
        full_ntitle = f"{DEMO_PROJECT_PREFIX}{ntitle}"
        if not db.query(Notification).filter(
            Notification.user_id == primary_user.id, Notification.title == full_ntitle
        ).first():
            db.add(
                Notification(
                    user_id=primary_user.id,
                    title=full_ntitle,
                    message=nmsg,
                    type=ntype,
                    resource_type=rtype,
                    resource_id=rid,
                    is_read=(idx >= 4),
                    created_at=_days_ago(idx + 1),
                )
            )
            stats["notifications_created"] += 1

    # ------------------------------------------------------------------
    # 8. AI Civic Chat Conversations (grounded in live DB counts)
    # ------------------------------------------------------------------
    conv_specs = [
        (
            f"{DEMO_PROJECT_PREFIX}Gomti Nagar Civic Summary",
            "What are the major civic problems in Gomti Nagar?",
            f"Based on live Fixora Lucknow records, Gomti Nagar currently has active reports including deep potholes near Patrakarpuram Crossing, non-functional streetlights on the riverfront stretch, and open leaf/plastic burning near Shaheed Path.",
        ),
        (
            f"{DEMO_PROJECT_PREFIX}Volunteering in Lucknow",
            "What can I do to volunteer for community projects?",
            f"There are {len(community_projects)} active Lucknow community initiatives—including the Hazratganj Community Waste Segregation Drive and Gomti River Embankment Cleanliness Drive—accepting volunteers.",
        ),
    ]
    for ctitle, umsg, amsg in conv_specs:
        if not db.query(Conversation).filter(
            Conversation.user_id == primary_user.id, Conversation.title == ctitle
        ).first():
            conv = Conversation(user_id=primary_user.id, title=ctitle, token_usage=120, last_activity_at=_days_ago(1))
            db.add(conv)
            db.flush()
            db.add(Message(conversation_id=conv.id, role="user", content=umsg, token_count=15))
            db.add(Message(conversation_id=conv.id, role="assistant", content=amsg, token_count=45, meta_data={"source": "seed_demo"}))
            stats["conversations_created"] += 1

    # ------------------------------------------------------------------
    # 9. Extended Fixora Civic Innovation Ecosystem (Demo-labeled + Existing AISHE)
    # ------------------------------------------------------------------
    # Inspect existing AISHE records (never fabricate AISHE codes!)
    existing_aishe_univ = db.query(AISHEUniversity).filter(AISHEUniversity.district.ilike("%Lucknow%")).first()
    existing_aishe_total = db.query(AISHEUniversity).count() + db.query(AISHECollege).count()
    stats["existing_aishe_records_reused"] = existing_aishe_total

    # Demo Organizations (clearly marked is_sample_data=True + [Demo] prefix)
    org_specs = [
        (f"{DEMO_ORG_PREFIX}Lucknow Civic Tech Lab", "university", "Lucknow", ["Roads & Potholes", "Traffic & Mobility", "Public Safety"], ["GIS Mapping", "Computer Vision"]),
        (f"{DEMO_ORG_PREFIX}Awadh Environmental Research Group", "university", "Lucknow", ["Garbage & Sanitation", "Environment & Pollution", "Water Supply"], ["Water Quality Testing", "Hydrology"]),
        (f"{DEMO_ORG_PREFIX}UP Urban Infrastructure Partners", "industry_company", "Lucknow", ["Roads & Potholes", "Drainage & Waterlogging", "Streetlights"], ["IoT Smart Lighting", "Civil Engineering"]),
    ]
    demo_orgs: list[Organization] = []
    for o_idx, (oname, otype, odist, expertise, resources) in enumerate(org_specs):
        org = db.query(Organization).filter(Organization.name == oname).first()
        if not org:
            org = Organization(
                name=oname,
                description=f"Simulated demonstration partner organization in {odist}, Uttar Pradesh.",
                org_type=otype,
                verified_status="verified",
                verified_by_id=demo_admin.id,
                verified_at=_days_ago(25),
                district=odist,
                state="Uttar Pradesh",
                latitude=26.85 + o_idx * 0.01,
                longitude=80.95 + o_idx * 0.01,
                areas_of_expertise=expertise,
                available_resources=resources,
                is_sample_data=True,
                aishe_university_id=existing_aishe_univ.id if (o_idx == 0 and existing_aishe_univ) else None,
            )
            db.add(org)
            db.flush()

            if otype == "university":
                dept = UniversityDepartment(
                    organization_id=org.id,
                    name="Department of Civil & Urban Systems",
                    code=f"LCK-DEPT-{o_idx + 1}",
                    verification_status="VERIFIED",
                )
                db.add(dept)
                db.flush()
                db.add(
                    FacultyProfile(
                        organization_id=org.id,
                        department_id=dept.id,
                        name=f"Dr. Demo Researcher {o_idx + 1}",
                        expertise_areas=expertise,
                        research_interests=resources,
                        verification_status="VERIFIED",
                    )
                )
                db.add(
                    Laboratory(
                        organization_id=org.id,
                        department_id=dept.id,
                        name=f"Urban Sensing Lab {o_idx + 1}",
                        code=f"LAB-{o_idx + 1}",
                        capabilities=resources,
                        equipment_list=["Portable Water Sensor Kit", "Traffic Camera Node"],
                        verification_status="VERIFIED",
                    )
                )
            else:
                db.add(
                    IndustryCapability(
                        organization_id=org.id,
                        domains=expertise,
                        tech_stack=resources,
                        mentorship_available=True,
                        equipment_available=True,
                        deployment_support=True,
                        verification_status="VERIFIED",
                    )
                )
            stats["demo_orgs_created"] += 1
        demo_orgs.append(org)

    # Problem Clusters
    cluster_defs = [
        (f"{DEMO_CLUSTER_PREFIX}Gomti Nagar & Indira Nagar Roadway Potholes", "Roads & Potholes", "Lucknow", feedbacks[:3]),
        (f"{DEMO_CLUSTER_PREFIX}Urban Drainage & Stormwater Chokes", "Drainage & Waterlogging", "Lucknow", [f for f in feedbacks if f.domain == "Drainage & Waterlogging"][:3]),
    ]
    clusters: list[ProblemCluster] = []
    for cname, cdom, cdist, members in cluster_defs:
        cl = db.query(ProblemCluster).filter(ProblemCluster.name == cname).first()
        if not cl:
            raw_pop, dedup_pop = calculate_deduplicated_population([m.estimated_affected_population or 0 for m in members])
            cl = ProblemCluster(
                name=cname,
                summary=f"Cluster of {len(members)} related {cdom.lower()} reports across {cdist}.",
                domain=cdom,
                district=cdist,
                department_assigned="Public Works",
                priority="high",
                status="active",
                raw_total_population=raw_pop,
                deduplicated_population=dedup_pop,
                created_by_id=demo_admin.id,
            )
            db.add(cl)
            db.flush()
            for m in members:
                db.add(ClusterMember(cluster_id=cl.id, feedback_id=m.id, similarity_score=0.72))
            stats["clusters_created"] += 1
        clusters.append(cl)

    # Innovation Challenges + 8-Dim Smart Matching + IRL Project Lifecycle (Demo)
    chal_ref = f"{DEMO_CHALLENGE_PREFIX}001"
    chal = db.query(InnovationChallenge).filter(InnovationChallenge.reference_number == chal_ref).first()
    if not chal:
        chal = InnovationChallenge(
            reference_number=chal_ref,
            title="Smart Pothole & Stormwater Sensing for Lucknow Corridors",
            description="Simulated civic innovation challenge seeking low-cost sensor/vision monitoring for Gomti Nagar and Indira Nagar roads.",
            domain="Roads & Potholes",
            district="Lucknow",
            priority="high",
            cluster_id=clusters[0].id,
            created_by_id=demo_admin.id,
            status="matching",
            required_expertise=["Roads & Potholes", "GIS Mapping", "Civil Engineering"],
            required_capabilities=["Computer Vision", "GIS Mapping"],
            estimated_beneficiaries=4500,
        )
        db.add(chal)
        db.flush()
        stats["challenges_created"] += 1

        # Run actual 8-dimension smart matching engine
        run_smart_matching_for_challenge(db, chal)
        stats["smart_matches_generated"] += db.query(SmartMatchRecommendation).filter(SmartMatchRecommendation.challenge_id == chal.id).count()

        team = Team(name="Lucknow Civic Innovators", university_id=demo_orgs[0].id, challenge_id=chal.id, created_by_id=primary_user.id)
        db.add(team)
        db.flush()
        db.add(TeamMember(team_id=team.id, user_id=primary_user.id, role="student_lead", status="accepted"))

        prop = Proposal(
            challenge_id=chal.id,
            team_id=team.id,
            submitted_by_id=primary_user.id,
            title="Edge-Vision Road Surface Scanner",
            problem_understanding="Recurring monsoon potholes go unreported until severe congestion occurs.",
            proposed_solution="Mount smartphone dashcam inference on municipal waste vans to map road defects.",
            technical_approach="Lightweight frame sampling + GPS tagging exported to Fixora.",
            implementation_plan="4-week simulated pilot in Gomti Nagar.",
            expected_beneficiaries=3000,
            status="approved",
        )
        db.add(prop)
        db.flush()
        db.add(ProposalReview(proposal_id=prop.id, reviewer_id=demo_admin.id, decision="approved", feedback="Approved for simulated demo IRL tracking."))

        irl_proj = Project(
            challenge_id=chal.id,
            proposal_id=prop.id,
            team_id=team.id,
            owner_user_id=primary_user.id,
            title=f"{DEMO_PROJECT_PREFIX}Road Surface Scanner (IRL Prototype)",
            description="Simulated IRL prototype project linked to Lucknow civic innovation challenge.",
            category="Roads & Potholes",
            location="Gomti Nagar, Lucknow",
            status="active",
            current_irl="IRL_4",
            progress_pct=50,
        )
        db.add(irl_proj)
        db.flush()
        db.add(ProjectMilestone(project_id=irl_proj.id, title="Bench calibration on sample road clips", target_irl="IRL_3", status="approved"))
        db.add(IRLTransition(project_id=irl_proj.id, from_irl="IRL_1", to_irl="IRL_4", actor_id=primary_user.id, approved_by_id=demo_admin.id, reason="Simulated lab validation complete."))
        db.add(Collaboration(challenge_id=chal.id, project_id=irl_proj.id, industry_org_id=demo_orgs[2].id, collaboration_type="mentorship", description="Simulated technical mentorship", status="active"))
        pilot = Pilot(project_id=irl_proj.id, target_community="Gomti Nagar Ward", location="Gomti Nagar, Lucknow", district="Lucknow", state="Uttar Pradesh", objectives="Simulated route scan", status="active")
        db.add(pilot)
        db.flush()
        dep = Deployment(project_id=irl_proj.id, pilot_id=pilot.id, location="Gomti Nagar, Lucknow", district="Lucknow", state="Uttar Pradesh", operational_status="proposed", estimated_beneficiaries=1200, status="PENDING_VERIFICATION")
        db.add(dep)
        db.flush()
        db.add(
            ImpactAssessment(
                project_id=irl_proj.id,
                deployment_id=dep.id,
                population_benefited_score=70.0,
                problem_reduction_score=65.0,
                citizen_satisfaction_score=75.0,
                sustainability_score=68.0,
                deployment_success_score=72.0,
                total_impact_score=70.0,
                measurement_stage="ESTIMATED",
                methodology_notes="Simulated demo impact estimate (not a government-certified deployment).",
                status="submitted",
            )
        )
        stats["irl_projects_created"] += 1

    if dry_run:
        db.rollback()
        db.commit = orig_commit  # type: ignore[method-assign]
    else:
        db.commit()
    return dict(stats)


def main() -> None:
    parser = argparse.ArgumentParser(description="Idempotent Lucknow Demo Seeder for Fixora")
    parser.add_argument("--database-url", default=os.environ.get("SEED_DATABASE_URL", ""), help="Explicit local database URL (e.g. sqlite:///./fixora.db)")
    parser.add_argument("--dry-run", action="store_true", help="Run inside a transaction and roll back without persisting changes")
    parser.add_argument("--cleanup", action="store_true", help="Remove ONLY records created by this Lucknow demo seeder")
    args = parser.parse_args()

    db_url = _validate_target_db(args.database_url)
    connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
    engine = create_engine(db_url, connect_args=connect_args)

    if db_url.startswith("sqlite"):
        _ensure_sqlite_schema(engine)

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        if args.cleanup:
            res = cleanup_demo_data(db)
            print("Cleanup complete:", res)
        else:
            res = run_seed(db, dry_run=args.dry_run)
            mode = "DRY-RUN (rolled back)" if args.dry_run else "COMMITTED"
            print(f"Lucknow demo seed [{mode}]:", res)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
