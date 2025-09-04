"""remove radius_meters from places table

Revision ID: 8cc049ad3588
Revises: 8767c41228ac
Create Date: 2025-09-04 12:35:43.091204+09:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8cc049ad3588'
down_revision = '8767c41228ac'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop radius_meters column from places table
    op.drop_column('places', 'radius_meters')


def downgrade() -> None:
    # Add radius_meters column back to places table
    op.add_column('places', sa.Column('radius_meters', sa.INTEGER(), nullable=False, server_default='500'))