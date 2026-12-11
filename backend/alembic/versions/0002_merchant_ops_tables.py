"""Create merchant operation tables: inventory_items, customers, distribution_transactions

Revision ID: 0002_merchant_ops_tables
Revises: 0001_create_core_tables
Create Date: 2026-12-11 17:25:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_merchant_ops_tables"
down_revision: Union[str, Sequence[str], None] = "0001_create_core_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "inventory_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("shop_id", sa.Integer(), nullable=False),
        sa.Column("item_name", sa.String(length=100), nullable=False),
        sa.Column(
            "unit",
            sa.Enum("KG", "LITRE", "UNIT", name="stock_unit_enum"),
            nullable=False,
        ),
        sa.Column("quantity_available", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("price_per_unit", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column(
            "minimum_threshold",
            sa.Numeric(precision=10, scale=2),
            server_default=sa.text("0.00"),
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
        sa.CheckConstraint(
            "quantity_available >= 0",
            name="quantity_non_negative",
        ),
        sa.CheckConstraint(
            "price_per_unit >= 0",
            name="price_non_negative",
        ),
        sa.CheckConstraint(
            "minimum_threshold >= 0",
            name="threshold_non_negative",
        ),
        sa.ForeignKeyConstraint(
            ["shop_id"],
            ["ration_shops.id"],
            name="fk_inventory_items_shop_id_ration_shops",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_inventory_items"),
        sa.UniqueConstraint(
            "shop_id",
            "item_name",
            name="uq_inventory_items_shop_id_item_name",
        ),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("ix_inventory_items_shop_id", "inventory_items", ["shop_id"], unique=False)

    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("shop_id", sa.Integer(), nullable=False),
        sa.Column("ration_card_number", sa.String(length=50), nullable=False),
        sa.Column(
            "card_type",
            sa.Enum("AAY", "PHH", "NPHH", "OTHER", name="ration_card_type_enum"),
            server_default="PHH",
            nullable=False,
        ),
        sa.Column("head_of_family", sa.String(length=120), nullable=False),
        sa.Column("phone_number", sa.String(length=20), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=False),
        sa.Column("family_members_count", sa.Integer(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("1"),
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
        sa.CheckConstraint(
            "family_members_count >= 1",
            name="family_members_positive",
        ),
        sa.ForeignKeyConstraint(
            ["shop_id"],
            ["ration_shops.id"],
            name="fk_customers_shop_id_ration_shops",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_customers"),
        sa.UniqueConstraint(
            "ration_card_number",
            name="uq_customers_ration_card_number",
        ),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("ix_customers_shop_id", "customers", ["shop_id"], unique=False)
    op.create_index("ix_customers_head_of_family", "customers", ["head_of_family"], unique=False)
    op.create_index("ix_customers_phone_number", "customers", ["phone_number"], unique=False)
    op.create_index("ix_customers_is_active", "customers", ["is_active"], unique=False)

    op.create_table(
        "distribution_transactions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("shop_id", sa.Integer(), nullable=False),
        sa.Column("merchant_id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("inventory_item_id", sa.Integer(), nullable=False),
        sa.Column("quantity_distributed", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("unit_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("total_amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("remarks", sa.String(length=255), nullable=True),
        sa.Column(
            "distributed_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "quantity_distributed > 0",
            name="quantity_positive",
        ),
        sa.CheckConstraint(
            "unit_price >= 0",
            name="unit_price_non_negative",
        ),
        sa.CheckConstraint(
            "total_amount >= 0",
            name="total_amount_non_negative",
        ),
        sa.ForeignKeyConstraint(
            ["shop_id"],
            ["ration_shops.id"],
            name="fk_distribution_transactions_shop_id_ration_shops",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["merchant_id"],
            ["merchants.id"],
            name="fk_distribution_transactions_merchant_id_merchants",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["customers.id"],
            name="fk_distribution_transactions_customer_id_customers",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["inventory_item_id"],
            ["inventory_items.id"],
            name="fk_distribution_transactions_inventory_item_id_inventory_items",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_distribution_transactions"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index(
        "ix_distribution_transactions_shop_id",
        "distribution_transactions",
        ["shop_id"],
        unique=False,
    )
    op.create_index(
        "ix_distribution_transactions_merchant_id",
        "distribution_transactions",
        ["merchant_id"],
        unique=False,
    )
    op.create_index(
        "ix_distribution_transactions_customer_id",
        "distribution_transactions",
        ["customer_id"],
        unique=False,
    )
    op.create_index(
        "ix_distribution_transactions_inventory_item_id",
        "distribution_transactions",
        ["inventory_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_distribution_transactions_distributed_at",
        "distribution_transactions",
        ["distributed_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("distribution_transactions")
    op.drop_table("customers")
    op.drop_table("inventory_items")
