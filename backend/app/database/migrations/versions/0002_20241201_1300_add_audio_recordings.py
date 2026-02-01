"""Add audio recordings table

Revision ID: 0002
Revises: 0001
Create Date: 2024-12-01 13:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create audio_recordings table
    op.create_table('audio_recordings',
        sa.Column('recording_id', sa.String(36), nullable=False),
        sa.Column('session_id', sa.String(36), nullable=False),
        sa.Column('file_path', sa.String(500), nullable=False),
        sa.Column('duration_seconds', sa.Float(), nullable=False),
        sa.Column('sample_rate', sa.Integer(), nullable=False),
        sa.Column('channels', sa.Integer(), nullable=False),
        sa.Column('bit_depth', sa.Integer(), nullable=False),
        sa.Column('recording_source', sa.String(20), nullable=False),
        sa.Column('raga_context', sa.String(50), nullable=True),
        sa.Column('take_number', sa.Integer(), nullable=False, default=1),
        sa.Column('file_size_bytes', sa.Integer(), nullable=False),
        sa.Column('checksum', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('recording_id'),
        sa.ForeignKeyConstraint(['session_id'], ['riyaz_sessions.session_id'], ondelete='CASCADE'),
        sa.UniqueConstraint('file_path')
    )
    
    # Create indexes for better query performance
    op.create_index('ix_audio_recordings_session_id', 'audio_recordings', ['session_id'])
    op.create_index('ix_audio_recordings_raga_context', 'audio_recordings', ['raga_context'])
    op.create_index('ix_audio_recordings_created_at', 'audio_recordings', ['created_at'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_audio_recordings_created_at', table_name='audio_recordings')
    op.drop_index('ix_audio_recordings_raga_context', table_name='audio_recordings')
    op.drop_index('ix_audio_recordings_session_id', table_name='audio_recordings')
    
    # Drop table
    op.drop_table('audio_recordings')