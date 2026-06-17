"""
FlagFlow seed script — creates demo data on first run.
Run via: python -m app.seed
"""

import asyncio
import uuid
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models import (
    AuditAction, AuditEntity, AuditLog, Environment, FeatureFlag,
    FlagEnvironment, FlagStatus, FlagType, MemberRole, Notification,
    NotificationType, User, Workspace, WorkspaceMember,
)


DEMO_FLAGS = [
    {"key": "new_checkout_flow",   "name": "New checkout flow",         "description": "Redesigned checkout with progress steps",    "type": FlagType.BOOLEAN},
    {"key": "ai_recommendations",  "name": "AI recommendations",        "description": "AI-powered product recommendations",          "type": FlagType.BOOLEAN},
    {"key": "dark_mode_beta",      "name": "Dark mode beta",            "description": "Dark mode for all users",                     "type": FlagType.BOOLEAN},
    {"key": "new_dashboard_v2",    "name": "Dashboard v2",              "description": "Redesigned analytics dashboard",              "type": FlagType.BOOLEAN},
    {"key": "payment_v3",          "name": "Payment v3",                "description": "New payment flow with UPI support",           "type": FlagType.BOOLEAN},
    {"key": "search_v2",           "name": "Search v2",                 "description": "Improved search with AI ranking",             "type": FlagType.BOOLEAN},
    {"key": "onboarding_tour",     "name": "Onboarding tour",           "description": "New user onboarding walkthrough",             "type": FlagType.BOOLEAN},
    {"key": "email_digest",        "name": "Email digest",              "description": "Weekly email digest feature",                 "type": FlagType.BOOLEAN},
]

# Which flags are enabled per environment
ENV_CONFIG = {
    "development": {"new_checkout_flow": True, "ai_recommendations": True, "dark_mode_beta": True, "new_dashboard_v2": True, "payment_v3": True, "search_v2": True, "onboarding_tour": True, "email_digest": True},
    "staging":     {"new_checkout_flow": True, "ai_recommendations": True, "dark_mode_beta": False, "new_dashboard_v2": True, "payment_v3": True, "search_v2": False, "onboarding_tour": True, "email_digest": False},
    "production":  {"new_checkout_flow": True, "ai_recommendations": True, "dark_mode_beta": False, "new_dashboard_v2": False, "payment_v3": True, "search_v2": False, "onboarding_tour": True, "email_digest": False},
}

ROLLOUT_CONFIG = {
    "production": {"new_checkout_flow": 50, "payment_v3": 25, "ai_recommendations": 100, "onboarding_tour": 100},
}


async def seed():
    async with AsyncSessionLocal() as db:
        # Check if already seeded
        from sqlalchemy import select
        existing = await db.execute(select(User).where(User.email == "demo@flagflow.dev"))
        if existing.scalar_one_or_none():
            print("Already seeded — skipping.")
            return

        print("Seeding demo data...")

        # Demo user
        user = User(
            email="demo@flagflow.dev",
            password_hash=hash_password("flagflow123"),
            full_name="Kajal Nemade",
            is_active=True,
            email_verified=True,
        )
        db.add(user)
        await db.flush()

        # Workspace
        workspace = Workspace(
            name="FlagFlow Demo",
            slug="flagflow-demo",
            owner_id=user.id,
        )
        db.add(workspace)
        await db.flush()

        member = WorkspaceMember(workspace_id=workspace.id, user_id=user.id, role=MemberRole.OWNER)
        db.add(member)
        await db.flush()

        # Second team member
        user2 = User(
            email="rohit@flagflow.dev",
            password_hash=hash_password("flagflow123"),
            full_name="Rohit Kumar",
            is_active=True,
            email_verified=True,
        )
        db.add(user2)
        await db.flush()

        member2 = WorkspaceMember(workspace_id=workspace.id, user_id=user2.id, role=MemberRole.ADMIN, invited_by=user.id)
        db.add(member2)
        await db.flush()

        # Environments
        envs = {}
        for env_data in [
            {"name": "Development", "slug": "development", "color": "#3b82f6", "sort_order": 0},
            {"name": "Staging",     "slug": "staging",     "color": "#f59e0b", "sort_order": 1},
            {"name": "Production",  "slug": "production",  "color": "#10b981", "is_production": True, "sort_order": 2},
        ]:
            env = Environment(workspace_id=workspace.id, **env_data)
            db.add(env)
            await db.flush()
            envs[env_data["slug"]] = env

        # Flags
        for flag_data in DEMO_FLAGS:
            flag = FeatureFlag(
                workspace_id=workspace.id,
                key=flag_data["key"],
                name=flag_data["name"],
                description=flag_data["description"],
                flag_type=flag_data["type"],
                created_by=user.id,
            )
            db.add(flag)
            await db.flush()

            for env_slug, env in envs.items():
                enabled = ENV_CONFIG.get(env_slug, {}).get(flag_data["key"], False)
                rollout = ROLLOUT_CONFIG.get(env_slug, {}).get(flag_data["key"], 100)
                fe = FlagEnvironment(
                    flag_id=flag.id,
                    environment_id=env.id,
                    enabled=enabled,
                    rollout_percentage=rollout,
                    updated_by=user.id,
                )
                db.add(fe)

        # Audit logs
        for action_data in [
            ("new_checkout_flow", AuditAction.ENABLED, "true → false"),
            ("payment_v3", AuditAction.UPDATED, "10% → 25%"),
            ("dark_mode_beta", AuditAction.DISABLED, "true → false"),
            ("search_v2", AuditAction.CREATED, "New flag"),
        ]:
            flag_key, action, change = action_data
            log = AuditLog(
                workspace_id=workspace.id,
                actor_id=user.id,
                actor_email=user.email,
                entity_type=AuditEntity.FEATURE_FLAG,
                entity_id=uuid.uuid4(),
                entity_name=flag_key,
                action=action,
                new_value={"change": change},
            )
            db.add(log)

        # Notifications
        for notif_data in [
            {"type": NotificationType.FLAG_TOGGLED, "title": "Flag toggled", "body": "new_checkout_flow was enabled in Production"},
            {"type": NotificationType.MEMBER_JOINED, "title": "New member", "body": "Rohit Kumar joined as Admin"},
        ]:
            notif = Notification(
                workspace_id=workspace.id,
                user_id=user.id,
                **notif_data,
                data={},
            )
            db.add(notif)

        await db.commit()
        print("✓ Seed complete!")
        print("  Login: demo@flagflow.dev / flagflow123")
        print("  Workspace: flagflow-demo")


if __name__ == "__main__":
    asyncio.run(seed())
