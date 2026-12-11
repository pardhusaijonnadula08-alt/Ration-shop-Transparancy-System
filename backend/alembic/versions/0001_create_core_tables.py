"""Create core tables: admins, merchants, ration_shops, merchant_shop_assignments

Revision ID: 0001_create_core_tables
Revises:
Create Date: 2026-12-11 14:40:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_create_core_tables"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "admins",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_admins"),
        sa.UniqueConstraint("email", name="uq_admins_email"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )

    op.create_table(
        "merchants",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("admin_id", sa.Integer(), nullable=True),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("phone_number", sa.String(length=20), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "account_status",
            sa.Enum("ACTIVE", "INACTIVE", "SUSPENDED", name="merchant_account_status"),
            server_default="ACTIVE",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["admin_id"],
            ["admins.id"],
            name="fk_merchants_admin_id_admins",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_merchants"),
        sa.UniqueConstraint("email", name="uq_merchants_email"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("ix_merchants_admin_id", "merchants", ["admin_id"], unique=False)
    op.create_index("ix_merchants_phone_number", "merchants", ["phone_number"], unique=False)
    op.create_index("ix_merchants_account_status", "merchants", ["account_status"], unique=False)

    op.create_table(
        "ration_shops",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("admin_id", sa.Integer(), nullable=True),
        sa.Column("shop_name", sa.String(length=150), nullable=False),
        sa.Column("shop_code", sa.String(length=50), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=False),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=100), nullable=False),
        sa.Column("pincode", sa.String(length=10), nullable=False),
        sa.Column("contact_number", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["admin_id"],
            ["admins.id"],
            name="fk_ration_shops_admin_id_admins",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ration_shops"),
        sa.UniqueConstraint("shop_code", name="uq_ration_shops_shop_code"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("ix_ration_shops_admin_id", "ration_shops", ["admin_id"], unique=False)
    op.create_index("ix_ration_shops_shop_name", "ration_shops", ["shop_name"], unique=False)
    op.create_index("ix_ration_shops_district", "ration_shops", ["district"], unique=False)
    op.create_index("ix_ration_shops_state", "ration_shops", ["state"], unique=False)
    op.create_index("ix_ration_shops_pincode", "ration_shops", ["pincode"], unique=False)

    op.create_table(
        "merchant_shop_assignments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("merchant_id", sa.Integer(), nullable=False),
        sa.Column("shop_id", sa.Integer(), nullable=False),
        sa.Column(
            "assigned_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "assignment_status",
            sa.Enum("ACTIVE", "INACTIVE", name="assignment_status_enum"),
            server_default="ACTIVE",
            nullable=False,
        ),
        sa.Column(
            "active_guard",
            sa.SmallInteger(),
            sa.Computed(
                "CASE WHEN assignment_status = 'ACTIVE' THEN 1 ELSE NULL END",
                persisted=True,
            ),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["merchant_id"],
            ["merchants.id"],
            name="fk_merchant_shop_assignments_merchant_id_merchants",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["shop_id"],
            ["ration_shops.id"],
            name="fk_merchant_shop_assignments_shop_id_ration_shops",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_merchant_shop_assignments"),
        sa.UniqueConstraint(
            "merchant_id",
            "shop_id",
            "active_guard",
            name="uq_merchant_shop_active_assignment",
        ),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index(
        "ix_merchant_shop_assignments_merchant_id",
        "merchant_shop_assignments",
        ["merchant_id"],
        unique=False,
    )
    op.create_index(
        "ix_merchant_shop_assignments_shop_id",
        "merchant_shop_assignments",
        ["shop_id"],
        unique=False,
    )
    op.create_index(
        "ix_merchant_shop_assignments_assignment_status",
        "merchant_shop_assignments",
        ["assignment_status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_merchant_shop_assignments_assignment_status",
        table_name="merchant_shop_assignments",
    )
    op.drop_index(
        "ix_merchant_shop_assignments_shop_id",
        table_name="merchant_shop_assignments",
    )
    op.drop_index(
        "ix_merchant_shop_assignments_merchant_id",
        table_name="merchant_shop_assignments",
    )
    op.drop_table("merchant_shop_assignments")

    op.drop_index("ix_ration_shops_pincode", table_name="ration_shops")
    op.drop_index("ix_ration_shops_state", table_name="ration_shops")
    op.drop_index("ix_ration_shops_district", table_name="ration_shops")
    op.drop_index("ix_ration_shops_shop_name", table_name="ration_shops")
    op.drop_index("ix_ration_shops_admin_id", table_name="ration_shops")
    op.drop_table("ration_shops")

    op.drop_index("ix_merchants_account_status", table_name="merchants")
    op.drop_index("ix_merchants_phone_number", table_name="merchants")
    op.drop_index("ix_merchants_admin_id", table_name="merchants")
    op.drop_table("merchants")

    op.drop_table("admins")
