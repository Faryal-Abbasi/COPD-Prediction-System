import 'dart:io';
import 'dart:typed_data';

Future<String> createRecordingPath() async {
  final fileName =
      'breathing_recording_${DateTime.now().millisecondsSinceEpoch}.wav';
  return '${Directory.systemTemp.path}/$fileName';
}

Future<Uint8List?> readRecordedAudioBytes(String recordingPath) async {
  try {
    final file = File(recordingPath);
    if (!await file.exists()) {
      return null;
    }
    return file.readAsBytes();
  } catch (_) {
    return null;
  }
}