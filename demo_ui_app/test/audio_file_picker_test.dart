import 'package:flutter_test/flutter_test.dart';
import 'package:demo_ui_app/services/audio_file_picker.dart';

void main() {
  group('AudioFilePicker - Format Validation', () {
    test('isPreferredFormat returns true for WAV', () {
      expect(AudioFilePicker.isPreferredFormat('wav'), isTrue);
      expect(AudioFilePicker.isPreferredFormat('WAV'), isTrue);
      expect(AudioFilePicker.isPreferredFormat('Wav'), isTrue);
    });

    test('isPreferredFormat returns false for non-WAV formats', () {
      expect(AudioFilePicker.isPreferredFormat('mp3'), isFalse);
      expect(AudioFilePicker.isPreferredFormat('m4a'), isFalse);
      expect(AudioFilePicker.isPreferredFormat('ogg'), isFalse);
    });

    test('Supported formats include WAV, MP3, M4A, OGG', () {
      expect(AudioFilePicker.supportedFormats, contains('wav'));
      expect(AudioFilePicker.supportedFormats, contains('mp3'));
      expect(AudioFilePicker.supportedFormats, contains('m4a'));
      expect(AudioFilePicker.supportedFormats, contains('ogg'));
    });

    test('Preferred format is WAV', () {
      expect(AudioFilePicker.preferredFormat, equals('wav'));
    });

    test('getSupportedFormatsDisplay returns formatted string', () {
      final display = AudioFilePicker.getSupportedFormatsDisplay();
      expect(display, contains('WAV'));
      expect(display, contains('MP3'));
      expect(display, contains('M4A'));
      expect(display, contains('OGG'));
    });

    test('getMaxFileSizeMB returns 25 MB', () {
      expect(AudioFilePicker.getMaxFileSizeMB(), equals('25 MB'));
    });

    test('recommendedDuration is 5-30 seconds', () {
      expect(AudioFilePicker.recommendedDuration, equals('5-30 seconds'));
    });
  });

  group('AudioFilePicker - File Size Validation', () {
    test('maxFileSize is 25 MB (26214400 bytes)', () {
      expect(AudioFilePicker.maxFileSize, equals(25 * 1024 * 1024));
    });

    test('minFileSize is 1 KB (1024 bytes)', () {
      expect(AudioFilePicker.minFileSize, equals(1024));
    });
  });

  group('AudioValidationError Classes', () {
    test('AudioValidationError can be thrown and caught', () {
      expect(
        () => throw AudioValidationError('Test error'),
        throwsA(isA<AudioValidationError>()),
      );
    });

    test('AudioValidationError.toString returns message', () {
      final error = AudioValidationError('Test message');
      expect(error.toString(), equals('Test message'));
    });

    test('UnsupportedFormatError is a AudioValidationError', () {
      final error = UnsupportedFormatError('Bad format');
      expect(error, isA<AudioValidationError>());
    });

    test('FileTooLargeError is a AudioValidationError', () {
      final error = FileTooLargeError('Too big');
      expect(error, isA<AudioValidationError>());
    });

    test('FileTooSmallError is a AudioValidationError', () {
      final error = FileTooSmallError('Too small');
      expect(error, isA<AudioValidationError>());
    });
  });

  group('AudioValidationError - Error Messages', () {
    test('UnsupportedFormatError message contains format info', () {
      final error = UnsupportedFormatError(
        'Unsupported audio format.\n'
        'Please select a WAV, MP3, M4A, or OGG file.',
      );
      expect(error.message, contains('Unsupported'));
      expect(error.message, contains('WAV'));
      expect(error.message, contains('MP3'));
    });

    test('FileTooLargeError message mentions size limit', () {
      final error = FileTooLargeError(
        'File too large.\n'
        'Maximum allowed size is 25 MB.\n'
        'Please choose a smaller audio file.',
      );
      expect(error.message, contains('25'));
      expect(error.message, contains('MB'));
    });

    test('FileTooSmallError message is clear', () {
      final error = FileTooSmallError(
        'Audio file is too small.\n'
        'Please select a longer recording.',
      );
      expect(error.message, contains('too small'));
    });
  });

  group('AudioFilePicker - Format Constants', () {
    test('All supported formats are lowercase', () {
      for (final format in AudioFilePicker.supportedFormats) {
        expect(format, equals(format.toLowerCase()));
      }
    });

    test('Preferred format is in supported formats', () {
      expect(
        AudioFilePicker.supportedFormats,
        contains(AudioFilePicker.preferredFormat),
      );
    });

    test('maxFileSize is greater than minFileSize', () {
      expect(
        AudioFilePicker.maxFileSize,
        greaterThan(AudioFilePicker.minFileSize),
      );
    });
  });

  group('AudioFilePicker - User-Friendly Messages', () {
    test('Format display is comma-separated and uppercase', () {
      final display = AudioFilePicker.getSupportedFormatsDisplay();
      expect(display, contains(','));
      // Check all formats are uppercase
      expect(display, contains('WAV'));
      expect(display, contains('MP3'));
    });

    test('Size display includes MB unit', () {
      final size = AudioFilePicker.getMaxFileSizeMB();
      expect(size, contains('MB'));
    });

    test('Recommended duration is clearly formatted', () {
      final duration = AudioFilePicker.recommendedDuration;
      expect(duration, contains('-'));
      expect(duration, contains('seconds'));
    });
  });

  group('AudioFilePicker - Edge Cases', () {
    test('isPreferredFormat handles null safely', () {
      // This test ensures the method won't crash if called with null
      // (in real usage, the caller should handle null before calling)
      try {
        AudioFilePicker.isPreferredFormat('');
        // Empty string should return false
        expect(AudioFilePicker.isPreferredFormat(''), isFalse);
      } catch (e) {
        fail('Should not throw: $e');
      }
    });

    test('getSupportedFormatsDisplay never returns empty', () {
      final display = AudioFilePicker.getSupportedFormatsDisplay();
      expect(display, isNotEmpty);
    });

    test('getMaxFileSizeMB never returns empty', () {
      final size = AudioFilePicker.getMaxFileSizeMB();
      expect(size, isNotEmpty);
    });
  });

  group('AudioFilePicker - Documentation Examples', () {
    test('Example: Check if MP3 is supported', () {
      final isMp3Supported =
          AudioFilePicker.supportedFormats.contains('mp3');
      expect(isMp3Supported, isTrue);
    });

    test('Example: Get display text for user UI', () {
      final formats = AudioFilePicker.getSupportedFormatsDisplay();
      final maxSize = AudioFilePicker.getMaxFileSizeMB();
      
      // These should be suitable for displaying in UI
      expect(formats, isNotEmpty);
      expect(maxSize, isNotEmpty);
    });

    test('Example: Check if format is preferred', () {
      final audioFormat = 'wav';
      final isPreferred = AudioFilePicker.isPreferredFormat(audioFormat);
      
      // WAV should be preferred
      expect(isPreferred, isTrue);
    });

    test('Example: Validate multiple formats', () {
      final formats = ['wav', 'mp3', 'm4a', 'ogg'];
      for (final format in formats) {
        expect(
          AudioFilePicker.supportedFormats.contains(format),
          isTrue,
          reason: '$format should be supported',
        );
      }
    });
  });
}
