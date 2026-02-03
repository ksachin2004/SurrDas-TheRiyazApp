"""Add new tables only (skip existing columns)

Revision ID: 0004
Revises: 0002
Create Date: 2024-12-02 15:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0004'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create pitch_contours table
    op.create_table('pitch_contours',
        sa.Column('contour_id', sa.String(36), nullable=False),
        sa.Column('recording_id', sa.String(36), nullable=False),
        sa.Column('extraction_algorithm', sa.String(50), nullable=False),
        sa.Column('algorithm_version', sa.String(20), nullable=False),
        sa.Column('timestamps', sa.LargeBinary(), nullable=True),
        sa.Column('frequencies', sa.LargeBinary(), nullable=True),
        sa.Column('confidences', sa.LargeBinary(), nullable=True),
        sa.Column('detected_swaras', sa.JSON(), nullable=True),
        sa.Column('note_onsets', sa.LargeBinary(), nullable=True),
        sa.Column('note_offsets', sa.LargeBinary(), nullable=True),
        sa.Column('voiced_percentage', sa.Float(), nullable=True),
        sa.Column('pitch_stability_score', sa.Float(), nullable=True),
        sa.Column('extracted_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('contour_id'),
        sa.ForeignKeyConstraint(['recording_id'], ['audio_recordings.recording_id'], ondelete='CASCADE')
    )
    op.create_index('ix_pitch_contours_recording_id', 'pitch_contours', ['recording_id'])
    
    # Create spectral_features table
    op.create_table('spectral_features',
        sa.Column('features_id', sa.String(36), nullable=False),
        sa.Column('recording_id', sa.String(36), nullable=False),
        sa.Column('spectral_centroid', sa.LargeBinary(), nullable=True),
        sa.Column('spectral_rolloff', sa.LargeBinary(), nullable=True),
        sa.Column('zero_crossing_rate', sa.LargeBinary(), nullable=True),
        sa.Column('mfcc_coefficients', sa.LargeBinary(), nullable=True),
        sa.Column('rms_energy', sa.LargeBinary(), nullable=True),
        sa.Column('amplitude_envelope', sa.LargeBinary(), nullable=True),
        sa.Column('silence_segments', sa.JSON(), nullable=True),
        sa.Column('breath_markers', sa.JSON(), nullable=True),
        sa.Column('extracted_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('features_id'),
        sa.ForeignKeyConstraint(['recording_id'], ['audio_recordings.recording_id'], ondelete='CASCADE')
    )
    op.create_index('ix_spectral_features_recording_id', 'spectral_features', ['recording_id'])
    
    # Create session_metrics table
    op.create_table('session_metrics',
        sa.Column('metrics_id', sa.String(36), nullable=False),
        sa.Column('session_id', sa.String(36), nullable=False),
        sa.Column('computation_algorithm', sa.String(50), nullable=False),
        sa.Column('algorithm_version', sa.String(20), nullable=False),
        sa.Column('swara_accuracy_stats', sa.JSON(), nullable=True),
        sa.Column('sustained_note_stability', sa.Float(), nullable=True),
        sa.Column('transition_smoothness', sa.Float(), nullable=True),
        sa.Column('vibrato_consistency', sa.Float(), nullable=True),
        sa.Column('rhythm_consistency', sa.Float(), nullable=True),
        sa.Column('phrase_timing_accuracy', sa.Float(), nullable=True),
        sa.Column('pitch_drift_over_time', sa.Float(), nullable=True),
        sa.Column('amplitude_decay_rate', sa.Float(), nullable=True),
        sa.Column('accuracy_degradation', sa.Float(), nullable=True),
        sa.Column('technical_proficiency_score', sa.Float(), nullable=True),
        sa.Column('musical_expression_score', sa.Float(), nullable=True),
        sa.Column('overall_session_score', sa.Float(), nullable=True),
        sa.Column('computed_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('metrics_id'),
        sa.ForeignKeyConstraint(['session_id'], ['riyaz_sessions.session_id'], ondelete='CASCADE')
    )
    op.create_index('ix_session_metrics_session_id', 'session_metrics', ['session_id'])
    
    # Create recording_metrics table
    op.create_table('recording_metrics',
        sa.Column('metrics_id', sa.String(36), nullable=False),
        sa.Column('recording_id', sa.String(36), nullable=False),
        sa.Column('note_level_accuracy', sa.JSON(), nullable=True),
        sa.Column('ornament_detection', sa.JSON(), nullable=True),
        sa.Column('breath_management_score', sa.Float(), nullable=True),
        sa.Column('improvement_from_previous', sa.Float(), nullable=True),
        sa.Column('consistency_with_session', sa.Float(), nullable=True),
        sa.Column('computed_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('metrics_id'),
        sa.ForeignKeyConstraint(['recording_id'], ['audio_recordings.recording_id'], ondelete='CASCADE')
    )
    op.create_index('ix_recording_metrics_recording_id', 'recording_metrics', ['recording_id'])
    
    # Create subjective_assessments table
    op.create_table('subjective_assessments',
        sa.Column('assessment_id', sa.String(36), nullable=False),
        sa.Column('session_id', sa.String(36), nullable=False),
        sa.Column('vocal_condition', sa.String(20), nullable=True),
        sa.Column('breath_control_feeling', sa.Integer(), nullable=True),
        sa.Column('throat_comfort', sa.Integer(), nullable=True),
        sa.Column('physical_tension', sa.Integer(), nullable=True),
        sa.Column('concentration_level', sa.Integer(), nullable=True),
        sa.Column('musical_satisfaction', sa.Integer(), nullable=True),
        sa.Column('emotional_connection', sa.Integer(), nullable=True),
        sa.Column('practice_motivation', sa.Integer(), nullable=True),
        sa.Column('noted_improvements', sa.Text(), nullable=True),
        sa.Column('identified_challenges', sa.Text(), nullable=True),
        sa.Column('breakthrough_moments', sa.Text(), nullable=True),
        sa.Column('technical_focus_areas', sa.JSON(), nullable=True),
        sa.Column('session_goals_met', sa.Boolean(), nullable=True),
        sa.Column('next_session_intentions', sa.Text(), nullable=True),
        sa.Column('assessment_time', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('assessment_delay_minutes', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('assessment_id'),
        sa.ForeignKeyConstraint(['session_id'], ['riyaz_sessions.session_id'], ondelete='CASCADE')
    )
    op.create_index('ix_subjective_assessments_session_id', 'subjective_assessments', ['session_id'])
    
    # Create daily_summaries table
    op.create_table('daily_summaries',
        sa.Column('summary_id', sa.String(36), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('practitioner_id', sa.String(36), nullable=True),
        sa.Column('total_practice_minutes', sa.Integer(), nullable=False, default=0),
        sa.Column('session_count', sa.Integer(), nullable=False, default=0),
        sa.Column('primary_ragas_practiced', sa.JSON(), nullable=True),
        sa.Column('avg_technical_score', sa.Float(), nullable=True),
        sa.Column('avg_musical_expression', sa.Float(), nullable=True),
        sa.Column('avg_pitch_accuracy', sa.Float(), nullable=True),
        sa.Column('avg_stability_score', sa.Float(), nullable=True),
        sa.Column('session_consistency', sa.Float(), nullable=True),
        sa.Column('raga_focus_consistency', sa.Float(), nullable=True),
        sa.Column('avg_satisfaction', sa.Float(), nullable=True),
        sa.Column('avg_vocal_condition', sa.Float(), nullable=True),
        sa.Column('avg_concentration', sa.Float(), nullable=True),
        sa.Column('computed_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.Column('source_data_version', sa.String(20), nullable=True),
        sa.PrimaryKeyConstraint('summary_id'),
        sa.UniqueConstraint('date')
    )
    op.create_index('ix_daily_summaries_date', 'daily_summaries', ['date'])
    
    # Create rolling_averages table
    op.create_table('rolling_averages',
        sa.Column('average_id', sa.String(36), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('window_days', sa.Integer(), nullable=False),
        sa.Column('technical_trend', sa.Float(), nullable=True),
        sa.Column('consistency_trend', sa.Float(), nullable=True),
        sa.Column('practice_frequency_trend', sa.Float(), nullable=True),
        sa.Column('percentile_rank_technical', sa.Float(), nullable=True),
        sa.Column('percentile_rank_consistency', sa.Float(), nullable=True),
        sa.Column('computed_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('average_id')
    )
    op.create_index('ix_rolling_averages_end_date', 'rolling_averages', ['end_date'])
    op.create_index('ix_rolling_averages_window_days', 'rolling_averages', ['window_days'])
    
    # Create consistency_indices table
    op.create_table('consistency_indices',
        sa.Column('index_id', sa.String(36), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('practice_frequency_score', sa.Float(), nullable=True),
        sa.Column('session_length_consistency', sa.Float(), nullable=True),
        sa.Column('time_of_day_consistency', sa.Float(), nullable=True),
        sa.Column('raga_focus_consistency', sa.Float(), nullable=True),
        sa.Column('technical_consistency', sa.Float(), nullable=True),
        sa.Column('improvement_rate_consistency', sa.Float(), nullable=True),
        sa.Column('computed_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
        sa.PrimaryKeyConstraint('index_id')
    )


def downgrade() -> None:
    # Drop new tables
    op.drop_table('consistency_indices')
    op.drop_table('rolling_averages')
    op.drop_table('daily_summaries')
    op.drop_table('subjective_assessments')
    op.drop_table('recording_metrics')
    op.drop_table('session_metrics')
    op.drop_table('spectral_features')
    op.drop_table('pitch_contours')