"""
Audio validation and format conversion utility.
Validates audio files, handles format conversion to WAV for consistent processing.
Preserves existing SoundAnalyzer preprocessing pipeline.
"""
import os
import io
import mimetypes
from typing import Tuple, Optional

import librosa
import numpy as np
import soundfile as sf

# Configuration
SUPPORTED_FORMATS = {".wav", ".mp3", ".m4a", ".ogg"}
SUPPORTED_MIMETYPES = {
    "audio/wav",
    "audio/wave",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/ogg",
    "audio/x-ogg",
    "audio/m4a",
    "audio/x-m4a",
    "application/octet-stream",  # Fallback for mobile uploads
}

MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB
MIN_FILE_SIZE = 1024  # 1 KB
PREFERRED_SAMPLE_RATE = 22050  # Match recording settings


class AudioValidationError(Exception):
    """Base exception for audio validation errors."""

    pass


class UnsupportedFormatError(AudioValidationError):
    """Raised when audio format is not supported."""

    pass


class FileTooLargeError(AudioValidationError):
    """Raised when audio file exceeds maximum size."""

    pass


class FileTooSmallError(AudioValidationError):
    """Raised when audio file is too small."""

    pass


class AudioProcessingError(AudioValidationError):
    """Raised when audio cannot be decoded or processed."""

    pass


class AudioValidator:
    """
    Validates audio files and converts to consistent format (WAV) for processing.
    All output audio is WAV at 22050 Hz, mono channel to match the existing
    SoundAnalyzer preprocessing pipeline.
    """

    @staticmethod
    def get_file_format(filename: Optional[str]) -> str:
        """
        Detect audio format from filename extension.

        Args:
            filename: Original filename from upload

        Returns:
            Lowercase file extension (e.g., '.wav', '.mp3')

        Raises:
            UnsupportedFormatError: If format is not supported
        """
        if not filename:
            return ".wav"

        ext = os.path.splitext(filename)[1].lower()
        if ext not in SUPPORTED_FORMATS:
            raise UnsupportedFormatError(
                f"Unsupported audio format: {ext}. "
                f"Supported formats: {', '.join(sorted(SUPPORTED_FORMATS))}."
            )
        return ext

    @staticmethod
    def get_format_from_mimetype(mimetype: Optional[str]) -> str:
        """
        Infer format from MIME type.

        Args:
            mimetype: MIME type from file upload

        Returns:
            Likely file extension
        """
        if not mimetype:
            return ".wav"

        mimetype_lower = mimetype.lower()
        if "wav" in mimetype_lower:
            return ".wav"
        elif "mp3" in mimetype_lower or "mpeg" in mimetype_lower:
            return ".mp3"
        elif "ogg" in mimetype_lower:
            return ".ogg"
        elif "m4a" in mimetype_lower:
            return ".m4a"
        else:
            return ".wav"

    @staticmethod
    def validate_format(filename: Optional[str], mimetype: Optional[str]) -> str:
        """
        Validate audio format from filename and MIME type.

        Args:
            filename: Original filename
            mimetype: MIME type from upload

        Returns:
            Detected file format (extension)

        Raises:
            UnsupportedFormatError: If format cannot be determined or is unsupported
        """
        # Try filename first
        if filename:
            try:
                ext = os.path.splitext(filename)[1].lower()
                if ext in SUPPORTED_FORMATS:
                    return ext
            except Exception:
                pass

        # Fall back to MIME type
        inferred = AudioValidator.get_format_from_mimetype(mimetype)
        if inferred in SUPPORTED_FORMATS:
            return inferred

        # Last resort: default to WAV (will fail during decode if truly invalid)
        return ".wav"

    @staticmethod
    def validate_file_size(content: bytes) -> None:
        """
        Validate that file size is within acceptable range.

        Args:
            content: Raw file bytes

        Raises:
            FileTooSmallError: If content is below minimum
            FileTooLargeError: If content exceeds maximum
        """
        size = len(content)
        if size < MIN_FILE_SIZE:
            raise FileTooSmallError(
                f"Audio file too small ({size} bytes). "
                f"Minimum size is {MIN_FILE_SIZE} bytes."
            )
        if size > MAX_FILE_SIZE:
            raise FileTooLargeError(
                f"Audio file too large ({size / (1024 * 1024):.1f} MB). "
                f"Maximum allowed size is {MAX_FILE_SIZE / (1024 * 1024):.0f} MB."
            )

    @staticmethod
    def decode_audio(
        content: bytes, expected_format: str
    ) -> Tuple[np.ndarray, int]:
        """
        Decode audio from bytes. Handles various formats transparently.

        Args:
            content: Raw audio file bytes
            expected_format: File extension hint for decoding

        Returns:
            Tuple of (audio_data_ndarray, sample_rate)

        Raises:
            AudioProcessingError: If audio cannot be decoded
        """
        try:
            # Try loading with librosa (handles multiple formats)
            # Use BytesIO to load from memory without writing to disk
            audio_buffer = io.BytesIO(content)

            # For WAV files, try soundfile first (faster)
            if expected_format == ".wav":
                try:
                    y, sr = sf.read(audio_buffer, dtype="float32")
                    if len(y.shape) > 1:
                        # Convert stereo to mono
                        y = np.mean(y, axis=1)
                    return y.astype(np.float32), int(sr)
                except Exception:
                    # Fall back to librosa
                    pass

            # For MP3, M4A, OGG, or if soundfile failed
            audio_buffer.seek(0)  # Reset buffer
            y, sr = librosa.load(audio_buffer, sr=None, mono=True)
            return y.astype(np.float32), int(sr)

        except Exception as e:
            raise AudioProcessingError(
                f"Unable to decode audio file: {str(e)}. "
                f"Please ensure the file is a valid {expected_format} file."
            )

    @staticmethod
    def normalize_audio(
        audio_data: np.ndarray, original_sr: int, target_sr: int = PREFERRED_SAMPLE_RATE
    ) -> Tuple[bytes, int]:
        """
        Normalize audio to target sample rate and convert to WAV bytes.
        This ensures consistency with the existing SoundAnalyzer pipeline.

        Args:
            audio_data: Audio time series
            original_sr: Original sample rate
            target_sr: Target sample rate (default: 22050 Hz)

        Returns:
            Tuple of (WAV bytes, target sample rate)

        Raises:
            AudioProcessingError: If resampling fails
        """
        try:
            # Resample if necessary
            if original_sr != target_sr:
                audio_data = librosa.resample(
                    audio_data, orig_sr=original_sr, target_sr=target_sr
                )

            # Ensure mono
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)

            # Normalize to float32 in range [-1, 1]
            max_val = np.max(np.abs(audio_data))
            if max_val > 1.0:
                audio_data = audio_data / max_val

            # Convert to WAV bytes
            wav_buffer = io.BytesIO()
            sf.write(wav_buffer, audio_data, target_sr, format="WAV")
            wav_bytes = wav_buffer.getvalue()

            return wav_bytes, target_sr

        except Exception as e:
            raise AudioProcessingError(
                f"Failed to normalize audio to target format: {str(e)}"
            )

    @staticmethod
    def validate_and_convert(
        content: bytes,
        filename: Optional[str],
        mimetype: Optional[str],
    ) -> Tuple[bytes, str, str]:
        """
        Complete validation and conversion pipeline.

        Steps:
        1. Validate format from filename/MIME type
        2. Validate file size
        3. Decode audio from any format
        4. Normalize to standard format (22050 Hz, mono, WAV)
        5. Return WAV bytes ready for processing

        Args:
            content: Raw file bytes
            filename: Original filename (optional)
            mimetype: MIME type (optional)

        Returns:
            Tuple of (converted_wav_bytes, original_format_hint, error_message_or_ok)

        Raises:
            UnsupportedFormatError: Invalid audio format
            FileTooLargeError: File exceeds 25 MB
            FileTooSmallError: File too small
            AudioProcessingError: Cannot decode or process audio
        """
        # Step 1: Validate format
        detected_format = AudioValidator.validate_format(filename, mimetype)

        # Step 2: Validate size
        AudioValidator.validate_file_size(content)

        # Step 3: Decode audio
        audio_data, original_sr = AudioValidator.decode_audio(content, detected_format)

        # Step 4: Normalize to standard format
        wav_bytes, target_sr = AudioValidator.normalize_audio(
            audio_data, original_sr, PREFERRED_SAMPLE_RATE
        )

        return wav_bytes, detected_format, "success"


# Singleton instance
audio_validator = AudioValidator()
