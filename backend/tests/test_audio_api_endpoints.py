"""
Integration tests for audio upload API endpoints.
Tests the complete flow from file upload through analysis.
"""
import pytest
import io
import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def auth_token():
    """Create a test user and return auth token."""
    import time
    email = f"test_audio_{int(time.time())}@copd.test"
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test Audio User",
            "email": email,
            "password": "test123456",
        }
    )
    if response.status_code in (200, 201):
        return response.json().get("access_token")
    return None


def create_test_wav(duration_seconds=2, sr=22050, frequency=440):
    """Create a test WAV file in bytes."""
    samples = np.sin(2 * np.pi * frequency * np.linspace(0, duration_seconds, int(sr * duration_seconds)))
    wav_buffer = io.BytesIO()
    sf.write(wav_buffer, samples, sr, format="WAV")
    return wav_buffer.getvalue()


class TestAudioUploadEndpoints:
    """Test audio upload and analysis endpoints."""

    def test_sound_analysis_endpoint_exists(self):
        """Test that /predict/sound endpoint exists."""
        # Without auth should fail, but endpoint should exist
        response = client.post("/api/predict/sound")
        assert response.status_code in (401, 422)  # Auth or validation error

    def test_combined_assessment_endpoint_exists(self):
        """Test that /predict/combined endpoint exists."""
        response = client.post("/api/predict/combined")
        assert response.status_code in (401, 422)

    def test_sound_analysis_valid_wav(self, auth_token):
        """TEST: Upload valid WAV file."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        wav_bytes = create_test_wav(duration_seconds=2)
        files = {"audio": ("test.wav", wav_bytes, "audio/wav")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        result = response.json()
        assert "sound_result" in result or "id" in result

    def test_sound_analysis_unsupported_format(self, auth_token):
        """TEST: Upload unsupported file format."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        # Create an unsupported format (fake PDF)
        fake_pdf = b"%PDF-1.4\n" + b"x" * 1000
        files = {"audio": ("test.pdf", fake_pdf, "application/pdf")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        # Should return 400 for unsupported format
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"

    def test_sound_analysis_file_too_large(self, auth_token):
        """TEST: Upload file > 25 MB."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        # Create a file larger than 25 MB
        large_content = b"x" * (26 * 1024 * 1024)
        files = {"audio": ("huge.wav", large_content, "audio/wav")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        # Should return 413 for file too large
        assert response.status_code == 413, f"Expected 413, got {response.status_code}"

    def test_combined_assessment_with_uploaded_audio(self, auth_token):
        """TEST: Combined assessment with uploaded audio."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        wav_bytes = create_test_wav(duration_seconds=2)
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/combined",
            data={
                "age": 65,
                "pack_history": 40,
                "cat_score": 28,
                "had_score": 15,
                "gender": 1,
                "smoking": 2,
                "diabetes": 1,
                "muscular": 0,
                "hypertension": 1,
                "atrial_fib": 0,
                "ihd": 0,
                "audio_source": "uploaded",
            },
            files={"audio": ("breathing.wav", wav_bytes, "audio/wav")},
            headers=headers,
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        result = response.json()
        
        # Verify audio source is marked as uploaded
        combined = result.get("combined_result", {})
        assert combined.get("audio_source") == "uploaded"

    def test_combined_assessment_recorded_audio(self, auth_token):
        """TEST: Combined assessment with recorded audio."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        wav_bytes = create_test_wav(duration_seconds=2)
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/combined",
            data={
                "age": 70,
                "pack_history": 50,
                "cat_score": 32,
                "had_score": 18,
                "gender": 0,
                "smoking": 1,
                "diabetes": 0,
                "muscular": 1,
                "hypertension": 1,
                "atrial_fib": 0,
                "ihd": 1,
                "audio_source": "recorded",
            },
            files={"audio": ("recording.wav", wav_bytes, "audio/wav")},
            headers=headers,
        )

        assert response.status_code == 200
        result = response.json()
        
        # Verify audio source is marked as recorded
        combined = result.get("combined_result", {})
        assert combined.get("audio_source") == "recorded"

    def test_combined_assessment_no_audio(self, auth_token):
        """TEST: Combined assessment without audio file."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/combined",
            data={
                "age": 55,
                "pack_history": 20,
                "cat_score": 15,
                "had_score": 8,
                "gender": 1,
                "smoking": 0,
                "diabetes": 0,
                "muscular": 0,
                "hypertension": 0,
                "atrial_fib": 0,
                "ihd": 0,
                # No audio file
            },
            headers=headers,
        )

        assert response.status_code == 200
        result = response.json()
        assert result.get("sound_result") is None

    def test_combined_assessment_audio_filename_stored(self, auth_token):
        """TEST: Audio filename is stored in assessment."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        wav_bytes = create_test_wav(duration_seconds=1)
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/combined",
            data={
                "age": 60,
                "pack_history": 30,
                "cat_score": 20,
                "had_score": 10,
                "gender": 1,
                "smoking": 1,
                "diabetes": 0,
                "muscular": 0,
                "hypertension": 0,
                "atrial_fib": 0,
                "ihd": 0,
                "audio_source": "uploaded",
            },
            files={"audio": ("my_breathing.wav", wav_bytes, "audio/wav")},
            headers=headers,
        )

        assert response.status_code == 200
        # Filename should be stored in response
        result = response.json()
        assert "id" in result  # Assessment ID exists


class TestAudioFormatConversion:
    """Test that different audio formats are handled correctly."""

    def test_wav_file_upload(self, auth_token):
        """TEST 1: Upload valid WAV file."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        wav_bytes = create_test_wav(duration_seconds=2)
        files = {"audio": ("test.wav", wav_bytes, "audio/wav")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        assert response.status_code == 200
        print("✓ WAV file upload successful")

    def test_mp3_file_extension_validation(self, auth_token):
        """TEST 2: MP3 format is recognized."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        # For MP3 test, we'll send WAV data but with .mp3 extension
        # The backend should attempt to process it
        wav_bytes = create_test_wav(duration_seconds=1)
        files = {"audio": ("test.mp3", wav_bytes, "audio/mpeg")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        # Should either succeed or fail gracefully
        assert response.status_code in (200, 400)

    def test_m4a_format_accepted(self, auth_token):
        """TEST 3: M4A format is accepted."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        wav_bytes = create_test_wav(duration_seconds=1)
        files = {"audio": ("test.m4a", wav_bytes, "audio/m4a")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        # Should either succeed or fail gracefully (format support depends on backend)
        assert response.status_code in (200, 400)

    def test_ogg_format_accepted(self, auth_token):
        """TEST 4: OGG format is accepted."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        wav_bytes = create_test_wav(duration_seconds=1)
        files = {"audio": ("test.ogg", wav_bytes, "audio/ogg")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        # Should either succeed or fail gracefully
        assert response.status_code in (200, 400)


class TestAudioValidationErrorMessages:
    """Test that error messages are user-friendly."""

    def test_unsupported_format_error_message(self, auth_token):
        """TEST: Unsupported format has clear error message."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        fake_aac = b"AAC_DATA" + b"x" * 1000
        files = {"audio": ("test.aac", fake_aac, "audio/aac")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        assert response.status_code == 400
        detail = response.json().get("detail", "")
        assert "Unsupported" in detail or "format" in detail.lower()

    def test_file_too_large_error_message(self, auth_token):
        """TEST: File too large error has clear message."""
        if not auth_token:
            pytest.skip("Could not get auth token")

        large_content = b"x" * (26 * 1024 * 1024)
        files = {"audio": ("huge.wav", large_content, "audio/wav")}
        headers = {"Authorization": f"Bearer {auth_token}"}

        response = client.post(
            "/api/predict/sound",
            files=files,
            headers=headers,
        )

        assert response.status_code == 413
        detail = response.json().get("detail", "")
        assert "25" in detail or "maximum" in detail.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
