"""
Schema-free audio service implementation.

Provides audio management functionality without Pydantic dependencies.
"""

import hashlib
import os
import sqlite3
import uuid
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import UploadFile


class AudioServiceFree:
    """Schema-free audio service."""
    
    def __init__(self):
        self.db_path = "./data/database/riyaz_tracker.db"
        self.audio_dir = "./data/audio/raw"
        os.makedirs(self.audio_dir, exist_ok=True)
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        return conn
    
    def _calculate_checksum(self, file_path: str) -> str:
        """Calculate file checksum."""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    async def upload_audio(self, session_id: uuid.UUID, file: UploadFile, take_number: int) -> Dict:
        """Upload an audio file."""
        recording_id = str(uuid.uuid4())
        
        # Create file path
        file_extension = os.path.splitext(file.filename)[1] if file.filename else ".wav"
        filename = f"{recording_id}{file_extension}"
        file_path = os.path.join(self.audio_dir, filename)
        
        # Save file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Get file info
        file_size = len(content)
        checksum = self._calculate_checksum(file_path)
        
        # Basic audio metadata (simplified)
        duration_seconds = 60.0  # Placeholder
        sample_rate = 44100  # Placeholder
        channels = 1  # Placeholder
        bit_depth = 16  # Placeholder
        
        # Save to database
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO audio_recordings (
                    recording_id, session_id, take_number, file_path, original_filename,
                    duration_seconds, sample_rate, channels, bit_depth, file_size_bytes,
                    checksum, format, uploaded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                recording_id,
                str(session_id),
                take_number,
                file_path,
                file.filename or "unknown.wav",
                duration_seconds,
                sample_rate,
                channels,
                bit_depth,
                file_size,
                checksum,
                file_extension.lstrip('.'),
                datetime.utcnow().isoformat()
            ))
            
            conn.commit()
            
            return {
                "recording_id": recording_id,
                "session_id": str(session_id),
                "take_number": take_number,
                "duration_seconds": duration_seconds,
                "file_size_bytes": file_size
            }
            
        finally:
            conn.close()
    
    async def get_recording(self, recording_id: uuid.UUID) -> Optional[Dict]:
        """Get a recording by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM audio_recordings WHERE recording_id = ?
            """, (str(recording_id),))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
            
        finally:
            conn.close()
    
    async def list_session_recordings(self, session_id: uuid.UUID) -> List[Dict]:
        """List all recordings for a session."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM audio_recordings 
                WHERE session_id = ?
                ORDER BY take_number
            """, (str(session_id),))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
            
        finally:
            conn.close()
    
    async def delete_recording(self, recording_id: uuid.UUID) -> bool:
        """Delete a recording."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Get file path first
            cursor.execute("""
                SELECT file_path FROM audio_recordings WHERE recording_id = ?
            """, (str(recording_id),))
            
            row = cursor.fetchone()
            if not row:
                return False
            
            file_path = row["file_path"]
            
            # Delete from database
            cursor.execute("""
                DELETE FROM audio_recordings WHERE recording_id = ?
            """, (str(recording_id),))
            
            if cursor.rowcount == 0:
                return False
            
            # Delete file
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except OSError:
                pass  # File deletion failed, but database record is removed
            
            conn.commit()
            return True
            
        finally:
            conn.close()
    
    async def get_recording_metadata(self, recording_id: uuid.UUID) -> Optional[Dict]:
        """Get detailed recording metadata."""
        recording = await self.get_recording(recording_id)
        if not recording:
            return None
        
        # Add integrity check
        file_path = recording["file_path"]
        integrity_verified = False
        
        if os.path.exists(file_path):
            current_checksum = self._calculate_checksum(file_path)
            integrity_verified = current_checksum == recording["checksum"]
        
        recording["integrity_verified"] = integrity_verified
        return recording