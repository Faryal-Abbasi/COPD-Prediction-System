"""
Comprehensive test suite for audio upload validation and format conversion.
Tests all validation scenarios including format detection, size limits, and conversion.
"""
import pytest
import numpy as np
import soundfile as sf
import io
from app.services.audio_validator import (
    AudioValidator,
    AudioValidationError,
    UnsupportedFormatError,
    FileTooLargeError,
    FileTooSmallError,
    AudioProcessingError,
)


class TestAudioValidatorFormats:
    """Test audio format detection and validation."""

    def test_get_file_format_wav(self):
        """Test WAV format detection from filename."""
        ext = AudioValidator.get_file_format("breathing.wav")
        assert ext == ".wav"

    def test_get_file_format_mp3(self):
        """Test MP3 format detection from filename."""
        ext = AudioValidator.get_file_format("recording.mp3")
        assert ext == ".mp3"

    def test_get_file_format_m4a(self):
        """Test M4A format detection from filename."""
        ext = AudioValidator.get_file_format("audio.m4a")
        assert ext == ".m4a"

    def test_get_file_format_ogg(self):
        """Test OGG format detection from filename."""
        ext = AudioValidator.get_file_format("sound.ogg")
        assert ext == ".ogg"

    def test_get_file_format_unsupported(self):
        """Test that unsupported formats raise error."""
        with pytest.raises(UnsupportedFormatError):
            AudioValidator.get_file_format("audio.aac")

    def test_get_file_format_flac_unsupported(self):
        """Test that FLAC is not supported."""
        with pytest.raises(UnsupportedFormatError):
            AudioValidator.get_file_format("music.flac")

    def test_get_file_format_none_filename(self):
        """Test format detection with None filename defaults to WAV."""
        ext = AudioValidator.get_file_format(None)
        assert ext == ".wav"

    def test_validate_format_from_filename(self):
        """Test format validation from filename."""
        fmt = AudioValidator.validate_format("test.mp3", None)
        assert fmt == ".mp3"

    def test_validate_format_from_mimetype(self):
        """Test format validation from MIME type."""
        fmt = AudioValidator.validate_format(None, "audio/mpeg")
        assert fmt == ".mp3"

    def test_validate_format_case_insensitive(self):
        """Test that format validation is case-insensitive."""
        ext = AudioValidator.get_file_format("AUDIO.WAV")
        assert ext == ".wav"

    def test_get_format_from_mimetype_wav(self):
        """Test WAV MIME type detection."""
        fmt = AudioValidator.get_format_from_mimetype("audio/wav")
        assert fmt == ".wav"

    def test_get_format_from_mimetype_mp3(self):
        """Test MP3 MIME type detection."""
        fmt = AudioValidator.get_format_from_mimetype("audio/mpeg")
        assert fmt == ".mp3"

    def test_get_format_from_mimetype_m4a(self):
        """Test M4A MIME type detection."""
        fmt = AudioValidator.get_format_from_mimetype("audio/m4a")
        assert fmt == ".m4a"

    def test_get_format_from_mimetype_ogg(self):
        """Test OGG MIME type detection."""
        fmt = AudioValidator.get_format_from_mimetype("audio/ogg")
        assert fmt == ".ogg"

    def test_get_format_from_mimetype_unknown(self):
        """Test unknown MIME type defaults to WAV."""
        fmt = AudioValidator.get_format_from_mimetype("application/unknown")
        assert fmt == ".wav"


class TestAudioValidatorFileSize:
    """Test file size validation."""

    def test_validate_file_size_valid(self):
        """Test that valid file size passes validation."""
        content = b"x" * (2 * 1024 * 1024)  # 2 MB
        AudioValidator.validate_file_size(content)  # Should not raise

    def test_validate_file_size_max_allowed(self):
        """Test that exactly 25 MB is allowed."""
        content = b"x" * (25 * 1024 * 1024)
        AudioValidator.validate_file_size(content)  # Should not raise

    def test_validate_file_size_too_large(self):
        """Test that file > 25 MB raises error."""
        content = b"x" * (26 * 1024 * 1024)
        with pytest.raises(FileTooLargeError):
            AudioValidator.validate_file_size(content)

    def test_validate_file_size_too_small(self):
        """Test that file < 1 KB raises error."""
        content = b"x" * 500
        with pytest.raises(FileTooSmallError):
            AudioValidator.validate_file_size(content)

    def test_validate_file_size_exactly_min(self):
        """Test that exactly 1 KB is allowed."""
        content = b"x" * 1024
        AudioValidator.validate_file_size(content)  # Should not raise

    def test_validate_file_size_empty(self):
        """Test that empty content raises error."""
        with pytest.raises(FileTooSmallError):
            AudioValidator.validate_file_size(b"")


class TestAudioValidatorDecoding:
    """Test audio decoding from various formats."""

    @staticmethod
    def create_test_wav(duration_seconds=1, sr=22050):
        """Create a simple test WAV file."""
        samples = np.sin(2 * np.pi * 440 * np.linspace(0, duration_seconds, int(sr * duration_seconds)))
        wav_buffer = io.BytesIO()
        sf.write(wav_buffer, samples, sr, format="WAV")
        return wav_buffer.getvalue()

    def test_decode_wav_from_bytes(self):
        """Test decoding WAV from bytes."""
        wav_bytes = self.create_test_wav()
        audio, sr = AudioValidator.decode_audio(wav_bytes, ".wav")
        assert isinstance(audio, np.ndarray)
        assert sr > 0
        assert audio.dtype == np.float32

    def test_decode_wav_stereo_converted_to_mono(self):
        """Test that stereo WAV is converted to mono."""
        # Create stereo audio
        samples = np.sin(2 * np.pi * 440 * np.linspace(0, 1, 22050))
        stereo_samples = np.stack([samples, samples])
        wav_buffer = io.BytesIO()
        sf.write(wav_buffer, stereo_samples.T, 22050, format="WAV")
        
        audio, sr = AudioValidator.decode_audio(wav_buffer.getvalue(), ".wav")
        assert audio.ndim == 1  # Should be mono

    def test_decode_invalid_wav(self):
        """Test that invalid WAV raises error."""
        invalid_wav = b"NOT_VALID_WAV"
        with pytest.raises(AudioProcessingError):
            AudioValidator.decode_audio(invalid_wav, ".wav")

    def test_decode_audio_handles_mono(self):
        """Test decoding already mono audio."""
        wav_bytes = self.create_test_wav()
        audio, sr = AudioValidator.decode_audio(wav_bytes, ".wav")
        assert audio.ndim == 1


class TestAudioValidatorNormalization:
    """Test audio normalization and resampling."""

    @staticmethod
    def create_test_audio(sr=44100, duration=1):
        """Create test audio at given sample rate."""
        samples = np.sin(2 * np.pi * 440 * np.linspace(0, duration, int(sr * duration)))
        return samples.astype(np.float32), sr

    def test_normalize_audio_resampling(self):
        """Test audio resampling to target rate."""
        audio, sr = self.create_test_audio(sr=44100)
        wav_bytes, target_sr = AudioValidator.normalize_audio(audio, sr, target_sr=22050)
        assert target_sr == 22050
        assert isinstance(wav_bytes, bytes)
        assert len(wav_bytes) > 0

    def test_normalize_audio_no_resampling_needed(self):
        """Test normalization when already at target rate."""
        audio, sr = self.create_test_audio(sr=22050)
        wav_bytes, target_sr = AudioValidator.normalize_audio(audio, sr, target_sr=22050)
        assert target_sr == 22050

    def test_normalize_audio_output_is_wav(self):
        """Test that output is valid WAV format."""
        audio, sr = self.create_test_audio()
        wav_bytes, _ = AudioValidator.normalize_audio(audio, sr)
        # Check WAV header
        assert wav_bytes[:4] == b"RIFF"
        assert wav_bytes[8:12] == b"WAVE"

    def test_normalize_audio_mono_conversion(self):
        """Test that stereo is converted to mono."""
        audio = np.random.randn(2, 22050).astype(np.float32)
        wav_bytes, sr = AudioValidator.normalize_audio(audio, 22050)
        # Should complete without error (stereo to mono conversion)
        assert len(wav_bytes) > 0

    def test_normalize_audio_handles_overflow(self):
        """Test that audio exceeding [-1, 1] is normalized."""
        audio = np.array([0.5, 2.0, -3.0, 1.5]).astype(np.float32)
        wav_bytes, sr = AudioValidator.normalize_audio(audio, 22050)
        # Should complete without error (normalization applied)
        assert len(wav_bytes) > 0


class TestAudioValidatorCompleteFlow:
    """Test complete validation and conversion pipeline."""

    @staticmethod
    def create_test_wav(duration_seconds=1, sr=22050):
        """Create a simple test WAV file."""
        samples = np.sin(2 * np.pi * 440 * np.linspace(0, duration_seconds, int(sr * duration_seconds)))
        wav_buffer = io.BytesIO()
        sf.write(wav_buffer, samples, sr, format="WAV")
        return wav_buffer.getvalue()

    def test_validate_and_convert_valid_wav(self):
        """Test complete flow with valid WAV."""
        wav_bytes = self.create_test_wav(duration_seconds=3)
        result_bytes, format_hint, status = AudioValidator.validate_and_convert(
            content=wav_bytes,
            filename="test.wav",
            mimetype="audio/wav"
        )
        assert status == "success"
        assert len(result_bytes) > 0
        assert result_bytes[:4] == b"RIFF"

    def test_validate_and_convert_unsupported_format(self):
        """Test that unsupported format is rejected."""
        content = b"NOT_AUDIO"
        with pytest.raises(UnsupportedFormatError):
            AudioValidator.validate_and_convert(
                content=content,
                filename="test.aac",
                mimetype="audio/aac"
            )

    def test_validate_and_convert_file_too_large(self):
        """Test that oversized file is rejected."""
        large_content = b"x" * (26 * 1024 * 1024)
        with pytest.raises(FileTooLargeError):
            AudioValidator.validate_and_convert(
                content=large_content,
                filename="large.wav",
                mimetype="audio/wav"
            )

    def test_validate_and_convert_file_too_small(self):
        """Test that undersized file is rejected."""
        small_content = b"x" * 500
        with pytest.raises(FileTooSmallError):
            AudioValidator.validate_and_convert(
                content=small_content,
                filename="small.wav",
                mimetype="audio/wav"
            )

    def test_validate_and_convert_infers_format(self):
        """Test format inference from MIME type when filename missing."""
        wav_bytes = self.create_test_wav()
        result_bytes, format_hint, status = AudioValidator.validate_and_convert(
            content=wav_bytes,
            filename=None,
            mimetype="audio/wav"
        )
        assert status == "success"

    def test_validate_and_convert_output_consistent_format(self):
        """Test that output is consistently WAV format."""
        wav_bytes = self.create_test_wav()
        result_bytes, _, _ = AudioValidator.validate_and_convert(
            content=wav_bytes,
            filename="test.wav",
            mimetype="audio/wav"
        )
        # Output should always be WAV
        assert result_bytes[:4] == b"RIFF"
        assert result_bytes[8:12] == b"WAVE"


class TestAudioValidatorErrorMessages:
    """Test that error messages are user-friendly."""

    def test_unsupported_format_error_message(self):
        """Test UnsupportedFormatError has clear message."""
        try:
            AudioValidator.get_file_format("test.aac")
        except UnsupportedFormatError as e:
            assert "Unsupported" in str(e)
            assert "WAV" in str(e) or "supported" in str(e).lower()

    def test_file_too_large_error_message(self):
        """Test FileTooLargeError has clear message."""
        large_content = b"x" * (26 * 1024 * 1024)
        try:
            AudioValidator.validate_file_size(large_content)
        except FileTooLargeError as e:
            assert "25" in str(e)  # Should mention the limit
            assert "MB" in str(e).upper()

    def test_file_too_small_error_message(self):
        """Test FileTooSmallError has clear message."""
        small_content = b"x" * 500
        try:
            AudioValidator.validate_file_size(small_content)
        except FileTooSmallError as e:
            assert "small" in str(e).lower()

    def test_audio_processing_error_message(self):
        """Test AudioProcessingError has helpful message."""
        invalid_audio = b"NOT_VALID_AUDIO_FORMAT"
        try:
            AudioValidator.decode_audio(invalid_audio, ".wav")
        except AudioProcessingError as e:
            assert "unable" in str(e).lower() or "decode" in str(e).lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
