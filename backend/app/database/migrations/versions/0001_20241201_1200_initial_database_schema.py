"""Initial database schema

Revision ID: 0001
Revises: 
Create Date: 2024-12-01 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create user_profile table
    op.create_table('user_profile',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('comfortable_lower_bound_hz', sa.Float(), nullable=True),
        sa.Column('comfortable_upper_bound_hz', sa.Float(), nullable=True),
        sa.Column('default_sa_frequency_hz', sa.Float(), nullable=False, default=220.0),
        sa.Column('typical_session_duration_minutes', sa.Integer(), nullable=True),
        sa.Column('preferred_practice_time', sa.String(length=20), nullable=True),
        sa.Column('confidence_threshold', sa.Float(), nullable=False, default=0.6),
        sa.Column('enable_fatigue_detection', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create raga_reference table
    op.create_table('raga_reference',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('aroha_swaras', sa.String(length=50), nullable=False),
        sa.Column('avaroha_swaras', sa.String(length=50), nullable=False),
        sa.Column('vadi', sa.String(length=10), nullable=False),
        sa.Column('samvadi', sa.String(length=10), nullable=False),
        sa.Column('varjya_swaras', sa.String(length=50), nullable=True),
        sa.Column('time_of_day', sa.String(length=20), nullable=True),
        sa.Column('mood_character', sa.String(length=30), nullable=True),
        sa.Column('typical_tempo_range_min', sa.Integer(), nullable=True),
        sa.Column('typical_tempo_range_max', sa.Integer(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    
    # Create riyaz_sessions table
    op.create_table('riyaz_sessions',
        sa.Column('session_id', sa.String(36), nullable=False),
        sa.Column('date', sa.DateTime(), nullable=False),
        sa.Column('start_time', sa.DateTime(), nullable=False),
        sa.Column('duration_minutes', sa.Integer(), nullable=False),
        sa.Column('raga', sa.String(length=50), nullable=False),
        sa.Column('practice_type', sa.String(length=20), nullable=False),
        sa.Column('reference_sa_hz', sa.Float(), nullable=True),
        sa.Column('self_assessed_quality', sa.Integer(), nullable=False),
        sa.Column('fatigue_level', sa.Integer(), nullable=False),
        sa.Column('mood', sa.String(length=20), nullable=True),
        sa.Column('practice_location', sa.String(length=50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('goals_for_session', sa.Text(), nullable=True),
        sa.Column('achievements_noted', sa.Text(), nullable=True),
        sa.Column('challenges_faced', sa.Text(), nullable=True),
        sa.Column('audio_file_path', sa.String(length=500), nullable=True),
        sa.Column('audio_quality_score', sa.Float(), nullable=True),
        sa.Column('analysis_completed', sa.Boolean(), nullable=False, default=False),
        sa.Column('analysis_version', sa.String(length=20), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('session_id')
    )
    
    # Create indexes for better query performance
    op.create_index('ix_riyaz_sessions_date', 'riyaz_sessions', ['date'])
    op.create_index('ix_riyaz_sessions_raga', 'riyaz_sessions', ['raga'])
    op.create_index('ix_riyaz_sessions_practice_type', 'riyaz_sessions', ['practice_type'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_riyaz_sessions_practice_type', table_name='riyaz_sessions')
    op.drop_index('ix_riyaz_sessions_raga', table_name='riyaz_sessions')
    op.drop_index('ix_riyaz_sessions_date', table_name='riyaz_sessions')
    
    # Drop tables
    op.drop_table('riyaz_sessions')
    op.drop_table('raga_reference')
    op.drop_table('user_profile')