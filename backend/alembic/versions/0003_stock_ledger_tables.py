"""Create stock_receipts and inventory_stock_movements ledger tables

Revision ID: 0003_stock_ledger_tables
Revises: 0002_merchant_ops_tables
Create Date: 2026-12-11 18:15:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_stock_ledger_tables"
down_revision: Union[str, Sequence[str], None] = "0002_merchant_ops_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "stock_receipts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("shop_id", sa.Integer(), nullable=False),
        sa.Column("inventory_item_id", sa.Integer(), nullable=False),
        sa.Column("admin_id", sa.Integer(), nullable=False),
        sa.Column("quantity_received", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("reference_number", sa.String(length=80), nullable=False),
        sa.Column("received_date", sa.Date(), nullable=False),
        sa.Column("remarks", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("quantity_received > 0", name="quantity_positive"),
        sa.ForeignKeyConstraint(
            ["shop_id"],
            ["ration_shops.id"],
            name="fk_stock_receipts_shop_id_ration_shops",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["inventory_item_id"],
            ["inventory_items.id"],
            name="fk_stock_receipts_inventory_item_id_inventory_items",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["admin_id"],
            ["admins.id"],
            name="fk_stock_receipts_admin_id_admins",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_stock_receipts"),
        sa.UniqueConstraint("reference_number", name="uq_stock_receipts_reference_number"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index("ix_stock_receipts_shop_id", "stock_receipts", ["shop_id"], unique=False)
    op.create_index(
        "ix_stock_receipts_inventory_item_id",
        "stock_receipts",
        ["inventory_item_id"],
        unique=False,
    )
    op.create_index("ix_stock_receipts_admin_id", "stock_receipts", ["admin_id"], unique=False)
    op.create_index(
        "ix_stock_receipts_received_date",
        "stock_receipts",
        ["received_date"],
        unique=False,
    )

    op.create_table(
        "inventory_stock_movements",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("shop_id", sa.Integer(), nullable=False),
        sa.Column("inventory_item_id", sa.Integer(), nullable=False),
        sa.Column(
            "movement_type",
            sa.Enum(
                "OPENING_STOCK",
                "STOCK_RECEIPT",
                "DISTRIBUTION_DEDUCTION",
                "POSITIVE_ADJUSTMENT",
                "NEGATIVE_ADJUSTMENT",
                name="stock_movement_type_enum",
            ),
            nullable=False,
        ),
        sa.Column("quantity", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("balance_after", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("stock_receipt_id", sa.Integer(), nullable=True),
        sa.Column("distribution_transaction_id", sa.Integer(), nullable=True),
        sa.Column(
            "recorded_by_role",
            sa.Enum("ADMIN", "MERCHANT", name="ledger_actor_role_enum"),
            nullable=False,
        ),
        sa.Column("recorded_by_id", sa.Integer(), nullable=False),
        sa.Column("remarks", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("quantity > 0", name="quantity_positive"),
        sa.CheckConstraint("balance_after >= 0", name="balance_non_negative"),
        sa.ForeignKeyConstraint(
            ["shop_id"],
            ["ration_shops.id"],
            name="fk_inventory_stock_movements_shop_id_ration_shops",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["inventory_item_id"],
            ["inventory_items.id"],
            name="fk_inventory_stock_movements_inventory_item_id_inventory_items",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["stock_receipt_id"],
            ["stock_receipts.id"],
            name="fk_inventory_stock_movements_stock_receipt_id_stock_receipts",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["distribution_transaction_id"],
            ["distribution_transactions.id"],
            name="fk_inventory_stock_movements_dist_tx_id_distribution_txs",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_inventory_stock_movements"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        mysql_engine="InnoDB",
    )
    op.create_index(
        "ix_inventory_stock_movements_shop_id",
        "inventory_stock_movements",
        ["shop_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_stock_movements_inventory_item_id",
        "inventory_stock_movements",
        ["inventory_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_stock_movements_movement_type",
        "inventory_stock_movements",
        ["movement_type"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_stock_movements_stock_receipt_id",
        "inventory_stock_movements",
        ["stock_receipt_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_stock_movements_distribution_transaction_id",
        "inventory_stock_movements",
        ["distribution_transaction_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_stock_movements_created_at",
        "inventory_stock_movements",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("inventory_stock_movements")
    op.drop_table("stock_receipts")
