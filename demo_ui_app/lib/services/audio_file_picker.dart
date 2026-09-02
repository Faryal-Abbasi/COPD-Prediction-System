import 'dart:io';
import 'dart:typed_data';
import 'package:file_picker/file_picker.dart';

class AudioValidationError implements Exception {
  final String message;
  AudioValidationError(this.message);
  
  @override
  String toString() => message;
}

class UnsupportedFormatError extends AudioValidationError {
  UnsupportedFormatError(String message) : super(message);
}

class FileTooLargeError extends AudioValidationError {
  FileTooLargeError(String message) : super(message);
}

class FileTooSmallError extends AudioValidationError {
  FileTooSmallError(String message) : super(message);
}

class AudioFilePicker {
  // Supported audio formats: WAV, MP3, M4A, OGG
  static const List<String> supportedFormats = ['wav', 'mp3', 'm4a', 'ogg'];
  
  // Preferred format (recommended)
  static const String preferredFormat = 'wav';
  
  // Maximum file size: 25 MB
  static const int maxFileSize = 25 * 1024 * 1024;
  
  // Minimum file size: 1 KB
  static const int minFileSize = 1024;
  
  // Recommended duration for user information (not enforced)
  static const String recommendedDuration = "5-30 seconds";

  /// Get information about supported formats for display to user
  static String getSupportedFormatsDisplay() {
    return supportedFormats.map((f) => f.toUpperCase()).join(', ');
  }

  /// Get maximum file size in MB for display
  static String getMaxFileSizeMB() {
    return '${maxFileSize ~/ (1024 * 1024)} MB';
  }

  /// Pick an audio file from device storage
  /// Returns null if user cancels
  /// Throws exception if file is invalid
  static Future<({String filename, Uint8List bytes, String format})?>
      pickAudioFile() async {
    try {
      final result = await FilePicker.platform.pickFiles(
        type: FileType.audio,
        allowMultiple: false,
      );

      if (result == null || result.files.isEmpty) {
        // User canceled
        return null;
      }

      final pickedFile = result.files.first;
      final filename = pickedFile.name;
      final fileExtension = filename.split('.').last.toLowerCase();

      // Validate extension
      if (!supportedFormats.contains(fileExtension)) {
        throw UnsupportedFormatError(
          'Unsupported audio format.\n'
          'Please select a WAV, MP3, M4A, or OGG file.',
        );
      }

      // Validate file size (front-end check - backend will also validate)
      if (pickedFile.size > maxFileSize) {
        throw FileTooLargeError(
          'File too large.\n'
          'Maximum allowed size is ${getMaxFileSizeMB()}.\n'
          'Please choose a smaller audio file.',
        );
      }

      // Read file bytes
      Uint8List? bytes;
      
      // For web and desktop
      if (pickedFile.bytes != null) {
        bytes = pickedFile.bytes!;
      }
      // For Android/iOS file paths
      else if (pickedFile.path != null) {
        final file = File(pickedFile.path!);
        if (!await file.exists()) {
          throw AudioValidationError(
            'Unable to read this audio file.\n'
            'Please choose another file.',
          );
        }
        bytes = await file.readAsBytes();
      }

      if (bytes == null || bytes.isEmpty) {
        throw AudioValidationError(
          'Unable to read this audio file.\n'
          'Please choose another file.',
        );
      }

      // Minimum file size validation (at least 1 KB)
      if (bytes.length < minFileSize) {
        throw FileTooSmallError(
          'Audio file is too small.\n'
          'Please select a longer recording.',
        );
      }

      return (filename: filename, bytes: bytes, format: fileExtension);
    } on AudioValidationError {
      rethrow;
    } on Exception catch (e) {
      // Catch any other exceptions and wrap them
      throw AudioValidationError(
        'Unable to select audio file.\n'
        'Please try again.',
      );
    }
  }

  /// Validate audio file without actually using it
  static Future<void> validateAudioFile(String filePath) async {
    final file = File(filePath);
    
    if (!await file.exists()) {
      throw AudioValidationError('Audio file not found.');
    }

    final filename = filePath.split('/').last;
    final fileExtension = filename.split('.').last.toLowerCase();

    if (!supportedFormats.contains(fileExtension)) {
      throw UnsupportedFormatError(
        'Unsupported audio format: .$fileExtension\n'
        'Supported formats: ${supportedFormats.join(', ')}',
      );
    }

    final stats = await file.stat();
    if (stats.size > maxFileSize) {
      throw FileTooLargeError(
        'File too large (${(stats.size / 1024 / 1024).toStringAsFixed(1)}MB).\n'
        'Maximum size is ${getMaxFileSizeMB()}.',
      );
    }

    if (stats.size < minFileSize) {
      throw FileTooSmallError(
        'Audio file is too small.',
      );
    }
  }

  /// Check if a format is the preferred format
  static bool isPreferredFormat(String format) {
    return format.toLowerCase() == preferredFormat;
  }
}
