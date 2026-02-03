"""
Test script for audio ingestion functionality.

Creates a test WAV file and tests the complete audio upload workflow.
"""

import json
import sys
import tempfile
import wave
from datetime import datetime
from pathlib import Path

import numpy as np
import requests


def create_test_wav_file(duration_seconds: float = 10.0) -> Path:
    """
    Create a test WAV file that meets the system requirements.
    
    Args:
        duration_seconds: Duration of the test audio
        
    Returns:
        Path to the created test WAV file
    """
    # Audio specifications matching system requirements
    sample_rate = 44100
    channels = 1
    bit_depth = 16
    
    # Generate test audio (sine wave)
    t = np.linspace(0, duration_seconds, int(sample_rate * duration_seconds), False)
    # Create a simple melody with multiple frequencies
    frequency1 = 220.0  # A3 (could be Sa)
    frequency2 = 293.66  # D4 (could be Re)
    frequency3 = 329.63  # E4 (could be Ga)
    
    # Create a simple melody pattern
    audio_data = (
        np.sin(2 * np.pi * frequency1 * t[:len(t)//3]) +
        np.sin(2 * np.pi * frequency2 * t[len(t)//3:2*len(t)//3]) +
        np.sin(2 * np.pi * frequency3 * t[2*len(t)//3:])
    )
    
    # Normalize and convert to 16-bit integers
    audio_data = (audio_data * 32767 * 0.5).astype(np.int16)
    
    # Create temporary WAV file
    temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    temp_path = Path(temp_file.name)
    temp_file.close()
    
    # Write WAV file
    with wave.open(str(temp_path), 'wb') as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(bit_depth // 8)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data.tobytes())
    
    print(f"✓ Created test WAV file: {temp_path}")
    print(f"  Duration: {duration_seconds}s, Sample rate: {sample_rate}Hz, Channels: {channels}, Bit depth: {bit_depth}")
    
    return temp_path


def create_test_session() -> str:
    """
    Create a test riyaz session for audio upload.
    
    Returns:
        Session ID of the created session
    """
    session_data = {
        "date": datetime.now().isoformat(),
        "start_time": datetime.now().isoformat(),
        "duration_minutes": 15,
        "raga": "Yaman",
        "practice_type": "akar",
        "self_assessed_quality": 4,
        "fatigue_level": 2,
        "notes": "Test session for audio ingestion"
    }
    
    try:
        response = requests.post(
            "http://127.0.0.1:8000/sessions/",
            json=session_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 201:
            data = response.json()
            session_id = data['session_id']
            print(f"✓ Created test session: {session_id}")
            return session_id
        else:
            print(f"✗ Failed to create test session: {response.status_code}")
            print(f"  Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"✗ Error creating test session: {e}")
        return None


def test_audio_upload(session_id: str, wav_file_path: Path) -> str:
    """
    Test audio file upload to a session.
    
    Args:
        session_id: ID of the session to upload to
        wav_file_path: Path to the WAV file to upload
        
    Returns:
        Recording ID if successful, None otherwise
    """
    try:
        with open(wav_file_path, 'rb') as audio_file:
            files = {'audio_file': ('test_audio.wav', audio_file, 'audio/wav')}
            
            response = requests.post(
                f"http://127.0.0.1:8000/sessions/{session_id}/audio",
                files=files
            )
        
        if response.status_code == 201:
            data = response.json()
            recording_id = data['recording_id']
            print(f"✓ Audio uploaded successfully: {recording_id}")
            print(f"  Take number: {data['take_number']}")
            print(f"  Duration: {data['duration_seconds']:.1f}s")
            print(f"  File size: {data['file_size_bytes']} bytes")
            return recording_id
        else:
            print(f"✗ Audio upload failed: {response.status_code}")
            print(f"  Response: {response.text}")
            return None
            
    except Exception as e:
        print(f"✗ Error uploading audio: {e}")
        return None


def test_audio_listing(session_id: str) -> bool:
    """
    Test listing audio recordings for a session.
    
    Args:
        session_id: ID of the session
        
    Returns:
        True if successful
    """
    try:
        response = requests.get(f"http://127.0.0.1:8000/sessions/{session_id}/audio")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Audio listing successful: {data['total_count']} recordings found")
            
            if data['recordings']:
                for recording in data['recordings']:
                    print(f"  Recording {recording['take_number']}: {recording['duration_seconds']:.1f}s")
            
            return True
        else:
            print(f"✗ Audio listing failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Error listing audio: {e}")
        return False


def test_audio_metadata(recording_id: str) -> bool:
    """
    Test retrieving detailed audio metadata.
    
    Args:
        recording_id: ID of the audio recording
        
    Returns:
        True if successful
    """
    try:
        response = requests.get(f"http://127.0.0.1:8000/sessions/audio/{recording_id}/metadata")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Audio metadata retrieved successfully")
            print(f"  Format: {data['format_info']}")
            print(f"  S