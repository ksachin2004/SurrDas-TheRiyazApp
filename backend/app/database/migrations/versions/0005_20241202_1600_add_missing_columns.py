"""Add missing columns to existing tables

Revision ID: 0005
Revises: 0004
Create Date: 2024-12-02 16:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add missing columns to riyaz_sessions table
    with op.batch_alter_table('riyaz_sessions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('schema_version', sa.Integer(), nullable=True, default=1))
    
    # Add missing columns to audio_recordings table
    with op.batch_alter_table('audio_recordings', schema=None) as batch_op:
        batch_op.add_column(sa.Column('file_format', sa.String(10), nullable=True, default='wav'))
        batch_op.add_column(sa.Column('segment_type', sa.String(20), nullable=True))
        batch_op.add_column(sa.Column('segment_focus', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('saptak_range', sa.String(20), nullable=True))
        batch_op.add_column(sa.Column('start_offset_seconds', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('peak_amplitude', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('rms_level', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('clipping_detected', sa.Boolean(), nullable=True, default=False))
        batch_op.add_column(sa.Column('noise_floor_db', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('recorded_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True))
        batch_op.add_column(sa.Column('processing_status', sa.String(20), nullable=True, default='raw'))


def downgrade() -> None:
    # Remove added columns from audio_recordings table
    with op.batch_alter_table('audio_recordings', schema=None) as batch_op:
        batch_op.drop_column('processing_status')
        batch_op.drop_column('recorded_at')
        batch_op.drop_column('noise_floor_db')
        batch_op.drop_column('clipping_detected')
        batch_op.drop_column('rms_level')
        batch_op.drop_column('peak_amplitude')
        batch_op.drop_column('start_offset_seconds')
        batch_op.drop_column('saptak_range')
        batch_op.drop_column('segment_focus')
        batch_op.drop_column('segment_type')
        batch_op.drop_column('file_format')
    
    # Remove added columns from riyaz_sessions table
    with op.batch_alter_table('riyaz_sessions', schema=None) as batch_op:
        batch_op.drop_column('schema_version')