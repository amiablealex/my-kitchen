"""stock_events: stock history for "Worth picking up" (0.43.0)

One row per change to an ingredient's stock (in / out), a staple marked used
up or cleared, or a suggestion dismissed. New table, nothing backfilled:
history starts when this runs.

Revision ID: b7e4d19c2a58
Revises: a5d19e3c7f20
Create Date: 2026-11-23

"""
from alembic import op
import sqlalchemy as sa


revision = 'b7e4d19c2a58'
down_revision = 'a5d19e3c7f20'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'stock_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ingredient_id', sa.Integer(), nullable=False),
        sa.Column('kind', sa.String(), nullable=False),
        sa.Column('source', sa.String(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['ingredient_id'], ['ingredients.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_stock_events_ingredient_created', 'stock_events',
                    ['ingredient_id', 'created_at'])


def downgrade():
    op.drop_index('ix_stock_events_ingredient_created', table_name='stock_events')
    op.drop_table('stock_events')
