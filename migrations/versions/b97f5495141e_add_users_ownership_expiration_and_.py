"""add users, ownership, expiration and daily stats

Revision ID: b97f5495141e
Revises: 98af1df77db8
"""

import sqlalchemy as sa
from alembic import op

revision = "b97f5495141e"
down_revision = "98af1df77db8"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "users" not in tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("username", sa.String(length=128), nullable=False),
            sa.Column("password_hash", sa.String(length=255), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_users_username", "users", ["username"], unique=True)

    if "daily_stats" not in tables:
        op.create_table(
            "daily_stats",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("link_id", sa.Integer(), nullable=False),
            sa.Column("stat_date", sa.Date(), nullable=False),
            sa.Column("access_count", sa.Integer(), server_default="0", nullable=False),
            sa.CheckConstraint("access_count >= 0", name="ck_daily_stats_access_count_non_negative"),
            sa.ForeignKeyConstraint(["link_id"], ["links.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("link_id", "stat_date", name="uq_daily_stats_link_date"),
        )
        op.create_index("ix_daily_stats_link_id", "daily_stats", ["link_id"])
        op.create_index("ix_daily_stats_stat_date", "daily_stats", ["stat_date"])

    link_columns = {column["name"] for column in sa.inspect(bind).get_columns("links")}
    link_indexes = {index["name"]: index for index in sa.inspect(bind).get_indexes("links")}
    with op.batch_alter_table("links", schema=None) as batch_op:
        if "owner_id" not in link_columns:
            batch_op.add_column(sa.Column("owner_id", sa.Integer(), nullable=True))
        if "expires_at" not in link_columns:
            batch_op.add_column(sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))
        if "is_active" not in link_columns:
            batch_op.add_column(sa.Column("is_active", sa.Boolean(), server_default="1", nullable=False))
        original_index = link_indexes.get("ix_links_original_url")
        if original_index and original_index.get("unique"):
            batch_op.drop_index("ix_links_original_url")
            batch_op.create_index("ix_links_original_url", ["original_url"], unique=False)
        if "ix_links_expires_at" not in link_indexes:
            batch_op.create_index("ix_links_expires_at", ["expires_at"])
        if "ix_links_is_active" not in link_indexes:
            batch_op.create_index("ix_links_is_active", ["is_active"])
        if "ix_links_owner_id" not in link_indexes:
            batch_op.create_index("ix_links_owner_id", ["owner_id"])
        foreign_keys = sa.inspect(bind).get_foreign_keys("links")
        if not any(foreign_key.get("name") == "fk_links_owner_id_users" for foreign_key in foreign_keys):
            batch_op.create_foreign_key(
                "fk_links_owner_id_users", "users", ["owner_id"], ["id"]
            )


def downgrade():
    with op.batch_alter_table("links", schema=None) as batch_op:
        batch_op.drop_constraint("fk_links_owner_id_users", type_="foreignkey")
        batch_op.drop_index("ix_links_owner_id")
        batch_op.drop_index("ix_links_is_active")
        batch_op.drop_index("ix_links_expires_at")
        batch_op.drop_index("ix_links_original_url")
        batch_op.create_index("ix_links_original_url", ["original_url"], unique=True)
        batch_op.drop_column("is_active")
        batch_op.drop_column("expires_at")
        batch_op.drop_column("owner_id")
    op.drop_table("daily_stats")
    op.drop_table("users")
