-- =============================================================================
-- FlagFlow — Production PostgreSQL Schema
-- Multi-tenant Feature Flag Management Platform
-- Version: 1.0.0
-- =============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- =============================================================================
-- ENUMS
-- =============================================================================

CREATE TYPE user_provider AS ENUM ('email', 'google', 'github');

CREATE TYPE workspace_plan AS ENUM ('free', 'pro', 'enterprise');

CREATE TYPE member_role AS ENUM ('owner', 'admin', 'editor', 'viewer');

CREATE TYPE flag_type AS ENUM ('boolean', 'string', 'number', 'json');

CREATE TYPE flag_status AS ENUM ('active', 'archived', 'deprecated');

CREATE TYPE rule_operator AS ENUM (
    'equals', 'not_equals',
    'contains', 'not_contains',
    'starts_with', 'ends_with',
    'greater_than', 'less_than',
    'greater_than_or_equal', 'less_than_or_equal',
    'in', 'not_in',
    'matches_regex',
    'semver_equal', 'semver_greater_than', 'semver_less_than'
);

CREATE TYPE rule_type AS ENUM ('targeting', 'percentage_rollout', 'segment');

CREATE TYPE audit_action AS ENUM (
    'created', 'updated', 'deleted',
    'enabled', 'disabled',
    'kill_switch_activated', 'kill_switch_deactivated',
    'member_invited', 'member_removed', 'member_role_changed',
    'api_key_created', 'api_key_revoked',
    'experiment_started', 'experiment_stopped'
);

CREATE TYPE audit_entity AS ENUM (
    'workspace', 'user', 'feature_flag', 'flag_environment',
    'targeting_rule', 'environment', 'api_key',
    'segment', 'experiment', 'workspace_member'
);

CREATE TYPE key_type AS ENUM ('server', 'client', 'mobile');

CREATE TYPE key_status AS ENUM ('active', 'revoked');

CREATE TYPE notification_type AS ENUM (
    'flag_toggled', 'kill_switch_activated',
    'member_invited', 'member_joined',
    'experiment_completed', 'flag_evaluation_spike',
    'workspace_invitation'
);

CREATE TYPE notification_channel AS ENUM ('in_app', 'email', 'slack', 'webhook');

CREATE TYPE experiment_status AS ENUM ('draft', 'running', 'paused', 'completed', 'archived');

CREATE TYPE variant_type AS ENUM ('control', 'treatment');

-- =============================================================================
-- TABLE: users
-- Central identity table. Supports email/password and OAuth providers.
-- One user can belong to many workspaces.
-- =============================================================================

CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email               TEXT NOT NULL,
    password_hash       TEXT,                          -- NULL for OAuth-only users
    full_name           TEXT NOT NULL,
    avatar_url          TEXT,
    provider            user_provider NOT NULL DEFAULT 'email',
    provider_id         TEXT,                          -- OAuth provider's user ID
    email_verified      BOOLEAN NOT NULL DEFAULT FALSE,
    email_verified_at   TIMESTAMPTZ,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at       TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Unique email globally (one account per email regardless of provider)
CREATE UNIQUE INDEX uq_users_email
    ON users (LOWER(email));

-- OAuth lookup: find user by provider + provider_id
CREATE UNIQUE INDEX uq_users_provider_id
    ON users (provider, provider_id)
    WHERE provider_id IS NOT NULL;

-- Active user lookup performance
CREATE INDEX idx_users_is_active
    ON users (is_active)
    WHERE is_active = TRUE;

-- =============================================================================
-- TABLE: workspaces
-- Top-level multi-tenant boundary. Every resource belongs to one workspace.
-- =============================================================================

CREATE TABLE workspaces (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            TEXT NOT NULL,
    slug            TEXT NOT NULL,                     -- URL-safe identifier e.g. "acme-corp"
    plan            workspace_plan NOT NULL DEFAULT 'free',
    logo_url        TEXT,
    owner_id        UUID NOT NULL REFERENCES users (id)
                        ON DELETE RESTRICT,            -- Cannot delete a user who owns workspaces
    max_members     INTEGER NOT NULL DEFAULT 5,
    max_flags       INTEGER NOT NULL DEFAULT 100,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_workspaces_slug
    ON workspaces (LOWER(slug));

CREATE INDEX idx_workspaces_owner_id
    ON workspaces (owner_id);

CREATE INDEX idx_workspaces_is_active
    ON workspaces (is_active)
    WHERE is_active = TRUE;

-- =============================================================================
-- TABLE: workspace_members
-- M2M join between users and workspaces with RBAC role.
-- A user can have exactly one role per workspace.
-- =============================================================================

CREATE TABLE workspace_members (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id)
                        ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users (id)
                        ON DELETE CASCADE,
    role            member_role NOT NULL DEFAULT 'viewer',
    invited_by      UUID REFERENCES users (id)
                        ON DELETE SET NULL,
    joined_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- One membership record per user per workspace
CREATE UNIQUE INDEX uq_workspace_members_user_workspace
    ON workspace_members (workspace_id, user_id);

CREATE INDEX idx_workspace_members_workspace_id
    ON workspace_members (workspace_id);

CREATE INDEX idx_workspace_members_user_id
    ON workspace_members (user_id);

-- Role-based queries (e.g. list all admins of a workspace)
CREATE INDEX idx_workspace_members_role
    ON workspace_members (workspace_id, role);

-- =============================================================================
-- TABLE: workspace_invitations
-- Pending email invitations to join a workspace.
-- Tokens are single-use and expire.
-- =============================================================================

CREATE TABLE workspace_invitations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id)
                        ON DELETE CASCADE,
    email           TEXT NOT NULL,
    role            member_role NOT NULL DEFAULT 'viewer',
    token           TEXT NOT NULL,                     -- Secure random token (SHA-256 hashed)
    invited_by      UUID NOT NULL REFERENCES users (id)
                        ON DELETE CASCADE,
    accepted        BOOLEAN NOT NULL DEFAULT FALSE,
    accepted_at     TIMESTAMPTZ,
    expires_at      TIMESTAMPTZ NOT NULL
                        DEFAULT (NOW() + INTERVAL '7 days'),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Token must be unique globally (used for lookup in invitation flow)
CREATE UNIQUE INDEX uq_workspace_invitations_token
    ON workspace_invitations (token);

-- One pending invite per email per workspace
CREATE UNIQUE INDEX uq_workspace_invitations_email_workspace
    ON workspace_invitations (workspace_id, LOWER(email))
    WHERE accepted = FALSE;

CREATE INDEX idx_workspace_invitations_workspace_id
    ON workspace_invitations (workspace_id);

-- Expired invitation cleanup index
CREATE INDEX idx_workspace_invitations_expires_at
    ON workspace_invitations (expires_at)
    WHERE accepted = FALSE;

-- =============================================================================
-- TABLE: environments
-- Logical deployment environments within a workspace.
-- Flags are configured independently per environment.
-- =============================================================================

CREATE TABLE environments (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id)
                        ON DELETE CASCADE,
    name            TEXT NOT NULL,                     -- "Production", "Staging", "Development"
    slug            TEXT NOT NULL,                     -- "production", "staging", "development"
    color           TEXT NOT NULL DEFAULT '#6366f1',   -- UI color for visual distinction
    description     TEXT,
    is_production   BOOLEAN NOT NULL DEFAULT FALSE,    -- Guards against accidental changes
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Slug must be unique per workspace
CREATE UNIQUE INDEX uq_environments_slug_workspace
    ON environments (workspace_id, LOWER(slug));

-- Name must be unique per workspace
CREATE UNIQUE INDEX uq_environments_name_workspace
    ON environments (workspace_id, LOWER(name));

CREATE INDEX idx_environments_workspace_id
    ON environments (workspace_id);

-- Only one production environment per workspace
CREATE UNIQUE INDEX uq_environments_one_production
    ON environments (workspace_id)
    WHERE is_production = TRUE;

-- =============================================================================
-- TABLE: api_keys
-- SDK authentication keys scoped to a workspace + environment.
-- Server keys have full read access; client keys are restricted.
-- =============================================================================

CREATE TABLE api_keys (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id)
                        ON DELETE CASCADE,
    environment_id  UUID NOT NULL REFERENCES environments (id)
                        ON DELETE CASCADE,
    name            TEXT NOT NULL,                     -- Human label e.g. "Production Server Key"
    key_prefix      TEXT NOT NULL,                     -- First 8 chars shown in UI e.g. "ff_prod_"
    key_hash        TEXT NOT NULL,                     -- bcrypt hash of the full key
    key_type        key_type NOT NULL DEFAULT 'server',
    status          key_status NOT NULL DEFAULT 'active',
    last_used_at    TIMESTAMPTZ,
    expires_at      TIMESTAMPTZ,                       -- NULL = never expires
    created_by      UUID NOT NULL REFERENCES users (id)
                        ON DELETE RESTRICT,
    revoked_by      UUID REFERENCES users (id)
                        ON DELETE SET NULL,
    revoked_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Key hash must be globally unique
CREATE UNIQUE INDEX uq_api_keys_hash
    ON api_keys (key_hash);

CREATE INDEX idx_api_keys_workspace_id
    ON api_keys (workspace_id);

CREATE INDEX idx_api_keys_environment_id
    ON api_keys (environment_id);

-- Fast active key lookup (hot path: every SDK request authenticates via key)
CREATE INDEX idx_api_keys_status
    ON api_keys (key_hash, status)
    WHERE status = 'active';

-- =============================================================================
-- TABLE: feature_flags
-- The core entity. A flag is workspace-scoped metadata.
-- Its actual on/off state lives in flag_environments.
-- =============================================================================

CREATE TABLE feature_flags (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id)
                        ON DELETE CASCADE,
    key             TEXT NOT NULL,                     -- Code-facing key e.g. "new-checkout-flow"
    name            TEXT NOT NULL,                     -- Human name e.g. "New Checkout Flow"
    description     TEXT,
    flag_type       flag_type NOT NULL DEFAULT 'boolean',
    status          flag_status NOT NULL DEFAULT 'active',
    tags            TEXT[] NOT NULL DEFAULT '{}',      -- Searchable labels
    permanent       BOOLEAN NOT NULL DEFAULT FALSE,    -- Prevent accidental deletion
    created_by      UUID NOT NULL REFERENCES users (id)
                        ON DELETE RESTRICT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Flag key must be unique within a workspace
CREATE UNIQUE INDEX uq_feature_flags_key_workspace
    ON feature_flags (workspace_id, LOWER(key))
    WHERE status != 'archived';

CREATE INDEX idx_feature_flags_workspace_id
    ON feature_flags (workspace_id);

CREATE INDEX idx_feature_flags_status
    ON feature_flags (workspace_id, status);

-- GIN index for tag-based filtering (WHERE 'payments' = ANY(tags))
CREATE INDEX idx_feature_flags_tags
    ON feature_flags USING GIN (tags);

-- Full-text search on flag name and description
CREATE INDEX idx_feature_flags_fts
    ON feature_flags USING GIN (
        to_tsvector('english', name || ' ' || COALESCE(description, ''))
    );

-- =============================================================================
-- TABLE: flag_environments
-- Per-environment configuration for each flag.
-- This is where enabled/disabled and kill switch state lives.
-- =============================================================================

CREATE TABLE flag_environments (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    flag_id             UUID NOT NULL REFERENCES feature_flags (id)
                            ON DELETE CASCADE,
    environment_id      UUID NOT NULL REFERENCES environments (id)
                            ON DELETE CASCADE,
    enabled             BOOLEAN NOT NULL DEFAULT FALSE,
    kill_switch         BOOLEAN NOT NULL DEFAULT FALSE,  -- Overrides everything → always FALSE
    default_value       JSONB NOT NULL DEFAULT 'false',  -- Fallback when no rules match
    updated_by          UUID REFERENCES users (id)
                            ON DELETE SET NULL,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- One config record per flag per environment
CREATE UNIQUE INDEX uq_flag_environments_flag_env
    ON flag_environments (flag_id, environment_id);

-- Fast lookup: given a flag key + env, get the config
CREATE INDEX idx_flag_environments_flag_id
    ON flag_environments (flag_id);

CREATE INDEX idx_flag_environments_environment_id
    ON flag_environments (environment_id);

-- Quick query: all enabled flags in an environment
CREATE INDEX idx_flag_environments_enabled
    ON flag_environments (environment_id, enabled)
    WHERE enabled = TRUE;

-- =============================================================================
-- TABLE: flag_variants
-- Possible values a flag can return. For A/B testing and multivariate flags.
-- Boolean flags implicitly have true/false; this table stores named variants.
-- =============================================================================

CREATE TABLE flag_variants (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    flag_id         UUID NOT NULL REFERENCES feature_flags (id)
                        ON DELETE CASCADE,
    key             TEXT NOT NULL,                     -- "control", "treatment-a", "treatment-b"
    name            TEXT NOT NULL,                     -- Human label
    description     TEXT,
    value           JSONB NOT NULL,                    -- The actual value returned by the SDK
    variant_type    variant_type NOT NULL DEFAULT 'treatment',
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Variant key unique per flag
CREATE UNIQUE INDEX uq_flag_variants_key_flag
    ON flag_variants (flag_id, LOWER(key));

-- One control variant per flag
CREATE UNIQUE INDEX uq_flag_variants_one_control
    ON flag_variants (flag_id)
    WHERE variant_type = 'control';

CREATE INDEX idx_flag_variants_flag_id
    ON flag_variants (flag_id);

-- =============================================================================
-- TABLE: flag_rules
-- Targeting and rollout rules for a specific flag+environment combination.
-- Rules are evaluated in priority order (lower = higher priority).
-- =============================================================================

CREATE TABLE flag_rules (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    flag_env_id         UUID NOT NULL REFERENCES flag_environments (id)
                            ON DELETE CASCADE,
    rule_type           rule_type NOT NULL DEFAULT 'targeting',
    name                TEXT,                          -- Optional human label
    priority            INTEGER NOT NULL DEFAULT 0,   -- Lower = evaluated first
    enabled             BOOLEAN NOT NULL DEFAULT TRUE,

    -- Targeting rule fields
    attribute           TEXT,                          -- User context attribute e.g. "email", "plan"
    operator            rule_operator,                 -- Comparison operator
    values              JSONB,                         -- Values to match against

    -- Percentage rollout fields
    rollout_percentage  INTEGER CHECK (
                            rollout_percentage IS NULL
                            OR (rollout_percentage >= 0 AND rollout_percentage <= 100)
                        ),
    rollout_attribute   TEXT DEFAULT 'user_key',       -- Attribute to hash for consistent bucketing

    -- What to serve when this rule matches
    serve_variant_id    UUID REFERENCES flag_variants (id)
                            ON DELETE SET NULL,
    serve_value         JSONB,                         -- Used when no variants defined

    -- Segment reference (for rule_type = 'segment')
    segment_id          UUID,                          -- References segments(id) — declared below

    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_flag_rules_flag_env_id
    ON flag_rules (flag_env_id, priority);

CREATE INDEX idx_flag_rules_enabled
    ON flag_rules (flag_env_id, enabled, priority)
    WHERE enabled = TRUE;

-- =============================================================================
-- TABLE: segments
-- Reusable user groups defined by rule conditions.
-- Referenced by flag rules of type 'segment'.
-- =============================================================================

CREATE TABLE segments (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id)
                        ON DELETE CASCADE,
    name            TEXT NOT NULL,
    key             TEXT NOT NULL,
    description     TEXT,
    rules           JSONB NOT NULL DEFAULT '[]',       -- Array of {attribute, operator, values}
    created_by      UUID REFERENCES users (id)
                        ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Add FK after segments table exists
ALTER TABLE flag_rules
    ADD CONSTRAINT fk_flag_rules_segment_id
    FOREIGN KEY (segment_id) REFERENCES segments (id)
    ON DELETE SET NULL;

CREATE UNIQUE INDEX uq_segments_key_workspace
    ON segments (workspace_id, LOWER(key));

CREATE INDEX idx_segments_workspace_id
    ON segments (workspace_id);

-- =============================================================================
-- TABLE: flag_evaluations
-- Immutable log of every SDK flag evaluation.
-- Partitioned by month for scalability.
-- =============================================================================

CREATE TABLE flag_evaluations (
    id                  UUID NOT NULL DEFAULT uuid_generate_v4(),
    flag_id             UUID NOT NULL REFERENCES feature_flags (id)
                            ON DELETE CASCADE,
    environment_id      UUID NOT NULL REFERENCES environments (id)
                            ON DELETE CASCADE,
    api_key_id          UUID REFERENCES api_keys (id)
                            ON DELETE SET NULL,
    user_key            TEXT NOT NULL,                 -- Anonymous/authenticated user identifier
    user_context        JSONB NOT NULL DEFAULT '{}',   -- Attributes used during evaluation
    result_value        JSONB NOT NULL,                -- The value that was returned
    result_variant_id   UUID REFERENCES flag_variants (id)
                            ON DELETE SET NULL,
    rule_id             UUID,                          -- Which rule matched (if any)
    reason              TEXT NOT NULL,                 -- 'TARGETING_MATCH', 'ROLLOUT', 'DEFAULT', 'KILL_SWITCH'
    sdk_version         TEXT,
    evaluated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (id, evaluated_at)
) PARTITION BY RANGE (evaluated_at);

-- Monthly partitions (create via migration for current + future months)
CREATE TABLE flag_evaluations_2024_01 PARTITION OF flag_evaluations
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');

CREATE TABLE flag_evaluations_2024_02 PARTITION OF flag_evaluations
    FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');

-- Index on partition key first (required for partition pruning)
CREATE INDEX idx_flag_evaluations_evaluated_at
    ON flag_evaluations (evaluated_at DESC);

-- Analytics queries: how many times was flag X evaluated in env Y?
CREATE INDEX idx_flag_evaluations_flag_env
    ON flag_evaluations (flag_id, environment_id, evaluated_at DESC);

-- User-specific flag history
CREATE INDEX idx_flag_evaluations_user_key
    ON flag_evaluations (flag_id, environment_id, user_key, evaluated_at DESC);

-- A/B test result aggregation
CREATE INDEX idx_flag_evaluations_variant
    ON flag_evaluations (flag_id, result_variant_id, evaluated_at DESC)
    WHERE result_variant_id IS NOT NULL;

-- =============================================================================
-- TABLE: audit_logs
-- Immutable, append-only record of every write operation in the system.
-- Never update or delete rows from this table.
-- =============================================================================

CREATE TABLE audit_logs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id)
                        ON DELETE CASCADE,
    actor_id        UUID REFERENCES users (id)
                        ON DELETE SET NULL,            -- NULL if action was by system/SDK
    actor_email     TEXT,                              -- Denormalized for audit permanence
    entity_type     audit_entity NOT NULL,
    entity_id       UUID NOT NULL,
    entity_name     TEXT,                              -- Denormalized name at time of action
    action          audit_action NOT NULL,
    previous_value  JSONB,                             -- State before change
    new_value       JSONB,                             -- State after change
    ip_address      INET,
    user_agent      TEXT,
    request_id      TEXT,                              -- Correlation ID for request tracing
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Primary audit query: workspace activity feed (paginated, newest first)
CREATE INDEX idx_audit_logs_workspace_created
    ON audit_logs (workspace_id, created_at DESC);

-- Entity-specific history: all changes to a specific flag
CREATE INDEX idx_audit_logs_entity
    ON audit_logs (workspace_id, entity_type, entity_id, created_at DESC);

-- Actor history: what did user X do?
CREATE INDEX idx_audit_logs_actor
    ON audit_logs (workspace_id, actor_id, created_at DESC)
    WHERE actor_id IS NOT NULL;

-- Action filter: all "kill_switch_activated" events in workspace
CREATE INDEX idx_audit_logs_action
    ON audit_logs (workspace_id, action, created_at DESC);

-- =============================================================================
-- TABLE: notifications
-- In-app and external notifications for workspace members.
-- =============================================================================

CREATE TABLE notifications (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id    UUID NOT NULL REFERENCES workspaces (id)
                        ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users (id)
                        ON DELETE CASCADE,
    type            notification_type NOT NULL,
    channel         notification_channel NOT NULL DEFAULT 'in_app',
    title           TEXT NOT NULL,
    body            TEXT NOT NULL,
    data            JSONB NOT NULL DEFAULT '{}',       -- Contextual metadata for deep-linking
    read            BOOLEAN NOT NULL DEFAULT FALSE,
    read_at         TIMESTAMPTZ,
    sent            BOOLEAN NOT NULL DEFAULT FALSE,
    sent_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Inbox query: unread notifications for a user in a workspace
CREATE INDEX idx_notifications_user_unread
    ON notifications (workspace_id, user_id, created_at DESC)
    WHERE read = FALSE;

CREATE INDEX idx_notifications_user_id
    ON notifications (user_id, created_at DESC);

-- Pending dispatch queue for background email/slack sender
CREATE INDEX idx_notifications_pending_send
    ON notifications (created_at)
    WHERE sent = FALSE AND channel != 'in_app';

-- =============================================================================
-- TABLE: experiments
-- A/B test definitions linking flags to statistical analysis configuration.
-- =============================================================================

CREATE TABLE experiments (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    workspace_id        UUID NOT NULL REFERENCES workspaces (id)
                            ON DELETE CASCADE,
    flag_id             UUID NOT NULL REFERENCES feature_flags (id)
                            ON DELETE CASCADE,
    environment_id      UUID NOT NULL REFERENCES environments (id)
                            ON DELETE CASCADE,
    name                TEXT NOT NULL,
    hypothesis          TEXT,
    status              experiment_status NOT NULL DEFAULT 'draft',

    -- Traffic allocation
    traffic_percentage  INTEGER NOT NULL DEFAULT 100
                            CHECK (traffic_percentage BETWEEN 1 AND 100),

    -- Metrics configuration
    primary_metric      TEXT NOT NULL,                 -- e.g. "conversion_rate", "revenue_per_user"
    secondary_metrics   TEXT[] NOT NULL DEFAULT '{}',
    minimum_sample_size INTEGER,
    confidence_level    NUMERIC(4,3) NOT NULL DEFAULT 0.95
                            CHECK (confidence_level BETWEEN 0.5 AND 0.999),

    -- Lifecycle
    started_at          TIMESTAMPTZ,
    ended_at            TIMESTAMPTZ,
    created_by          UUID NOT NULL REFERENCES users (id)
                            ON DELETE RESTRICT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- One active experiment per flag per environment
CREATE UNIQUE INDEX uq_experiments_active_flag_env
    ON experiments (flag_id, environment_id)
    WHERE status IN ('running', 'paused');

CREATE INDEX idx_experiments_workspace_id
    ON experiments (workspace_id);

CREATE INDEX idx_experiments_flag_id
    ON experiments (flag_id);

CREATE INDEX idx_experiments_status
    ON experiments (workspace_id, status);

-- =============================================================================
-- TABLE: experiment_variants
-- Associates flag variants with traffic split percentages for an experiment.
-- Weights must sum to 100 per experiment.
-- =============================================================================

CREATE TABLE experiment_variants (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    experiment_id   UUID NOT NULL REFERENCES experiments (id)
                        ON DELETE CASCADE,
    variant_id      UUID NOT NULL REFERENCES flag_variants (id)
                        ON DELETE CASCADE,
    weight          INTEGER NOT NULL                   -- Traffic % for this variant
                        CHECK (weight BETWEEN 0 AND 100),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_experiment_variants_experiment_variant
    ON experiment_variants (experiment_id, variant_id);

CREATE INDEX idx_experiment_variants_experiment_id
    ON experiment_variants (experiment_id);

-- =============================================================================
-- REFRESH TOKENS (Auth)
-- One-time-use refresh tokens with rotation support.
-- =============================================================================

CREATE TABLE refresh_tokens (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users (id)
                        ON DELETE CASCADE,
    token_hash      TEXT NOT NULL,                     -- SHA-256 hash of the actual token
    family_id       UUID NOT NULL DEFAULT uuid_generate_v4(), -- Token rotation family
    revoked         BOOLEAN NOT NULL DEFAULT FALSE,
    revoked_at      TIMESTAMPTZ,
    replaced_by     UUID REFERENCES refresh_tokens (id)
                        ON DELETE SET NULL,
    expires_at      TIMESTAMPTZ NOT NULL
                        DEFAULT (NOW() + INTERVAL '30 days'),
    user_agent      TEXT,
    ip_address      INET,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_refresh_tokens_hash
    ON refresh_tokens (token_hash);

CREATE INDEX idx_refresh_tokens_user_id
    ON refresh_tokens (user_id)
    WHERE revoked = FALSE;

-- Cleanup index for expired token purge job
CREATE INDEX idx_refresh_tokens_expires_at
    ON refresh_tokens (expires_at)
    WHERE revoked = FALSE;

-- Detect refresh token reuse attacks (entire family should be revoked)
CREATE INDEX idx_refresh_tokens_family_id
    ON refresh_tokens (family_id);

-- =============================================================================
-- TRIGGERS: updated_at auto-update
-- =============================================================================

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'users', 'workspaces', 'workspace_members',
        'environments', 'feature_flags', 'flag_environments',
        'flag_rules', 'segments', 'experiments'
    ]
    LOOP
        EXECUTE format(
            'CREATE TRIGGER trg_%s_updated_at
             BEFORE UPDATE ON %s
             FOR EACH ROW EXECUTE FUNCTION set_updated_at()',
            t, t
        );
    END LOOP;
END;
$$;

-- =============================================================================
-- FUNCTION: auto-create flag_environments on new environment
-- When a new environment is added, scaffold flag_environment rows for all
-- existing flags in the workspace (defaulting to disabled).
-- =============================================================================

CREATE OR REPLACE FUNCTION scaffold_flag_environments()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO flag_environments (flag_id, environment_id, enabled)
    SELECT f.id, NEW.id, FALSE
    FROM feature_flags f
    WHERE f.workspace_id = NEW.workspace_id
      AND f.status = 'active'
    ON CONFLICT DO NOTHING;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_scaffold_flag_environments
AFTER INSERT ON environments
FOR EACH ROW EXECUTE FUNCTION scaffold_flag_environments();

-- =============================================================================
-- FUNCTION: auto-create flag_environments on new flag
-- Mirror of above — when a new flag is created, scaffold rows for all
-- existing environments in the workspace.
-- =============================================================================

CREATE OR REPLACE FUNCTION scaffold_flag_env_on_flag()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO flag_environments (flag_id, environment_id, enabled)
    SELECT NEW.id, e.id, FALSE
    FROM environments e
    WHERE e.workspace_id = NEW.workspace_id
    ON CONFLICT DO NOTHING;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_scaffold_flag_env_on_flag
AFTER INSERT ON feature_flags
FOR EACH ROW EXECUTE FUNCTION scaffold_flag_env_on_flag();

-- =============================================================================
-- ROW-LEVEL SECURITY (RLS)
-- Enable RLS on all tenant tables. Application sets app.current_workspace_id
-- and app.current_user_id on each DB session via SET LOCAL.
-- =============================================================================

ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspace_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE environments ENABLE ROW LEVEL SECURITY;
ALTER TABLE feature_flags ENABLE ROW LEVEL SECURITY;
ALTER TABLE flag_environments ENABLE ROW LEVEL SECURITY;
ALTER TABLE flag_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE experiments ENABLE ROW LEVEL SECURITY;
ALTER TABLE segments ENABLE ROW LEVEL SECURITY;

-- Example RLS policy (workspaces):
-- Users can only see workspaces they are members of.
CREATE POLICY workspaces_member_isolation ON workspaces
    FOR ALL
    USING (
        id IN (
            SELECT workspace_id FROM workspace_members
            WHERE user_id = (current_setting('app.current_user_id', TRUE))::UUID
        )
    );

-- =============================================================================
-- DEFAULT SEED: System environments
-- Every workspace gets three environments by default (handled in application
-- layer post-workspace creation, not in raw SQL seed).
-- =============================================================================
