import 'dart:typed_data';

import 'package:http/http.dart' as http;

Future<String> createRecordingPath() async => '';

Future<Uint8List?> readRecordedAudioBytes(String recordingPath) async {
  if (recordingPath.isEmpty) {
    return null;
  }

  try {
    final response = await http.get(Uri.parse(recordingPath));
    if (response.statusCode == 200 && response.bodyBytes.isNotEmpty) {
      return response.bodyBytes;
    }
  } catch (_) {}

  return null;
}