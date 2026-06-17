"""Unit tests verifying model structure."""
from app.core.database import Base
import app.models.models  # ensure registration


class TestModelMetadata:
    """Verify all expected tables are registered in SQLAlchemy metadata."""

    EXPECTED_TABLES = {
        "users", "refresh_tokens", "workspaces", "workspace_members",
        "workspace_invitations", "environments", "api_keys",
        "feature_flags", "flag_environments", "flag_rules",
        "audit_logs", "flag_evaluations", "notifications",
    }

    def test_all_tables_registered(self):
        registered = set(Base.metadata.tables.keys())
        assert self.EXPECTED_TABLES == registered

    def test_users_table_columns(self):
        cols = {c.name for c in Base.metadata.tables["users"].columns}
        required = {"id", "email", "password_hash", "full_name", "is_active", "created_at"}
        assert required <= cols

    def test_feature_flags_table_columns(self):
        cols = {c.name for c in Base.metadata.tables["feature_flags"].columns}
        required = {"id", "workspace_id", "key", "name", "flag_type", "status", "created_by"}
        assert required <= cols

    def test_flag_environments_table_columns(self):
        cols = {c.name for c in Base.metadata.tables["flag_environments"].columns}
        required = {"id", "flag_id", "environment_id", "enabled", "kill_switch", "rollout_percentage"}
        assert required <= cols

    def test_audit_logs_table_columns(self):
        cols = {c.name for c in Base.metadata.tables["audit_logs"].columns}
        required = {"id", "workspace_id", "actor_id", "entity_type", "entity_id", "action"}
        assert required <= cols

    def test_all_tables_have_primary_key(self):
        for table_name, table in Base.metadata.tables.items():
            pk_cols = [c for c in table.columns if c.primary_key]
            assert pk_cols, f"Table {table_name} has no primary key"

    def test_foreign_keys_reference_existing_tables(self):
        all_tables = set(Base.metadata.tables.keys())
        for table_name, table in Base.metadata.tables.items():
            for fk in table.foreign_key_constraints:
                for fk_col in fk.elements:
                    ref_table = str(fk_col.target_fullname).split(".")[0]
                    assert ref_table in all_tables, (
                        f"{table_name}: FK references missing table {ref_table}"
                    )

    def test_enum_values_coverage(self):
        from app.models.models import (
            MemberRole, FlagType, FlagStatus, AuditAction,
            AuditEntity, KeyType, KeyStatus, NotificationType, RuleType,
        )
        assert set(MemberRole) == {MemberRole.OWNER, MemberRole.ADMIN, MemberRole.EDITOR, MemberRole.VIEWER}
        assert set(FlagType) == {FlagType.BOOLEAN, FlagType.STRING, FlagType.NUMBER, FlagType.JSON}
        assert set(FlagStatus) == {FlagStatus.ACTIVE, FlagStatus.ARCHIVED}
        assert set(KeyType) == {KeyType.SERVER, KeyType.CLIENT}
        assert set(KeyStatus) == {KeyStatus.ACTIVE, KeyStatus.REVOKED}
