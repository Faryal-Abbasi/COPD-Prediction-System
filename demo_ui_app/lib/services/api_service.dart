import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';
import 'auth_manager.dart';

class ApiService {
  static const String baseUrl = 'http://192.168.252.38:8000/api';
  static String? _token;

  static void setToken(String token) {
    _token = token;
    AuthManager.saveToken(token);
  }

  static String? getToken() => _token;

  static Future<void> loadToken() async {
    _token = await AuthManager.getToken();
  }

  static Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        if (_token != null) 'Authorization': 'Bearer $_token',
      };

  static Map<String, String> get _authHeaders => {
        if (_token != null) 'Authorization': 'Bearer $_token',
      };

  // ── AUTH ──────────────────────────────────────────────

  static Future<Map<String, dynamic>> login(
      String email, String password) async {
    final res = await http.post(
      Uri.parse('$baseUrl/auth/login'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email, 'password': password}),
    );
    final data = jsonDecode(res.body);
    if (res.statusCode == 200 && data.containsKey('access_token')) {
      _token = data['access_token'];
      await AuthManager.saveToken(_token!);
      if (data['user'] != null) {
        await AuthManager.saveUser(
          id: data['user']['id'] ?? '',
          name: data['user']['name'] ?? '',
          email: data['user']['email'] ?? '',
        );
      }
    }
    return data;
  }

  static Future<Map<String, dynamic>> register(
      String name, String email, String password, {String? gender}) async {
    final body = {'name': name, 'email': email, 'password': password};
    if (gender != null) body['gender'] = gender;
    final res = await http.post(
      Uri.parse('$baseUrl/auth/register'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(body),
    );
    final data = jsonDecode(res.body);
    if (res.statusCode == 201 && data.containsKey('access_token')) {
      _token = data['access_token'];
      await AuthManager.saveToken(_token!);
      if (data['user'] != null) {
        await AuthManager.saveUser(
          id: data['user']['id'] ?? '',
          name: data['user']['name'] ?? '',
          email: data['user']['email'] ?? '',
        );
      }
    }
    return data;
  }

  static Future<Map<String, dynamic>> getProfile() async {
    final res = await http.get(
      Uri.parse('$baseUrl/auth/profile'),
      headers: _headers,
    );
    if (res.statusCode == 401) throw Exception('Unauthorized');
    return jsonDecode(res.body);
  }

  static Future<Map<String, dynamic>> updateProfile(
      Map<String, dynamic> data) async {
    final res = await http.put(
      Uri.parse('$baseUrl/auth/profile'),
      headers: _headers,
      body: jsonEncode(data),
    );
    return jsonDecode(res.body);
  }

  // ── SYMPTOMS PREDICTION ───────────────────────────────

  static Future<Map<String, dynamic>> forgotPassword(
      String email, String newPassword) async {
    final res = await http.post(
      Uri.parse('$baseUrl/auth/forgot-password'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email, 'new_password': newPassword}),
    );
    return jsonDecode(res.body);
  }

  static Future<Map<String, dynamic>> predictSymptoms(
      Map<String, dynamic> symptoms) async {
    final res = await http.post(
      Uri.parse('$baseUrl/predict/symptoms'),
      headers: _headers,
      body: jsonEncode(symptoms),
    );
    if (res.statusCode != 200) {
      final err = jsonDecode(res.body);
      throw Exception(err['detail'] ?? 'Prediction failed');
    }
    return jsonDecode(res.body);
  }

  // ── SOUND ANALYSIS ────────────────────────────────────

  static Future<Map<String, dynamic>> analyzeSound(
      Uint8List audioBytes, String filename) async {
    final uri = Uri.parse('$baseUrl/predict/sound');
    final request = http.MultipartRequest('POST', uri);

    if (_token != null) {
      request.headers['Authorization'] = 'Bearer $_token';
    }

    request.files.add(http.MultipartFile.fromBytes(
      'audio',
      audioBytes,
      filename: filename,
      contentType: MediaType('audio', 'wav'),
    ));

    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 200) {
      final err = jsonDecode(response.body);
      throw Exception(err['detail'] ?? 'Sound analysis failed');
    }
    return jsonDecode(response.body);
  }

  // ── COMBINED ASSESSMENT ───────────────────────────────

  static Future<Map<String, dynamic>> combinedAssessment({
    required Map<String, dynamic> symptoms,
    Uint8List? audioBytes,
    String? audioFilename,
    String audioSource = 'recorded', // 'recorded' or 'uploaded'
  }) async {
    final uri = Uri.parse('$baseUrl/predict/combined');
    final request = http.MultipartRequest('POST', uri);

    if (_token != null) {
      request.headers['Authorization'] = 'Bearer $_token';
    }

    // Add symptoms as form fields
    symptoms.forEach((key, value) {
      request.fields[key] = value.toString();
    });

    // Add audio source metadata
    request.fields['audio_source'] = audioSource;

    // Add audio file if provided.
    if (audioBytes != null) {
      request.files.add(http.MultipartFile.fromBytes(
        'audio',
        audioBytes,
        filename: audioFilename ?? 'recording.wav',
        contentType: MediaType('audio', 'wav'),
      ));
    }

    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode != 200) {
      final err = jsonDecode(response.body);
      throw Exception(err['detail'] ?? 'Combined assessment failed');
    }
    return jsonDecode(response.body);
  }

  // ── ASSESSMENTS ───────────────────────────────────────

  static Future<Map<String, dynamic>> getAssessments({
    int limit = 20,
    int skip = 0,
    String? assessmentType,
  }) async {
    String url = '$baseUrl/assessments?limit=$limit&skip=$skip';
    if (assessmentType != null) {
      url += '&assessment_type=$assessmentType';
    }
    final res = await http.get(Uri.parse(url), headers: _headers);
    if (res.statusCode != 200) {
      throw Exception('Failed to load assessments');
    }
    return jsonDecode(res.body);
  }

  static Future<Map<String, dynamic>> getAssessment(String id) async {
    final res = await http.get(
      Uri.parse('$baseUrl/assessments/$id'),
      headers: _headers,
    );
    if (res.statusCode != 200) {
      throw Exception('Assessment not found');
    }
    return jsonDecode(res.body);
  }

  static Future<void> deleteAssessment(String id) async {
    final res = await http.delete(
      Uri.parse('$baseUrl/assessments/$id'),
      headers: _headers,
    );
    if (res.statusCode != 200) {
      throw Exception('Failed to delete assessment');
    }
  }

  // ── DOCTORS ───────────────────────────────────────────

  static Future<Map<String, dynamic>> getNearbyDoctors(
    double lat,
    double lng, {
    int radius = 10000,
    String keyword = 'pulmonologist lung doctor COPD',
  }) async {
    final res = await http.get(
      Uri.parse(
          '$baseUrl/doctors/nearby?lat=$lat&lng=$lng&radius=$radius&keyword=${Uri.encodeComponent(keyword)}'),
      headers: _headers,
    );
    if (res.statusCode != 200) {
      throw Exception('Failed to find doctors');
    }
    return jsonDecode(res.body);
  }

  static Future<Map<String, dynamic>> getDoctorDetails(
      String placeId) async {
    final res = await http.get(
      Uri.parse('$baseUrl/doctors/details/$placeId'),
      headers: _headers,
    );
    return jsonDecode(res.body);
  }

  // ── REPORTS ───────────────────────────────────────────

  static Future<Map<String, dynamic>> generateReport(
      String assessmentId) async {
    final res = await http.post(
      Uri.parse('$baseUrl/reports/generate/$assessmentId'),
      headers: _headers,
    );
    if (res.statusCode != 200) {
      final err = jsonDecode(res.body);
      throw Exception(err['detail'] ?? 'Report generation failed');
    }
    return jsonDecode(res.body);
  }

  static Future<Uint8List> downloadReport(String reportId) async {
    final res = await http.get(
      Uri.parse('$baseUrl/reports/download/$reportId'),
      headers: _authHeaders,
    );
    if (res.statusCode != 200) {
      throw Exception('Failed to download report');
    }
    return res.bodyBytes;
  }

  static Future<List<dynamic>> listReports() async {
    final res = await http.get(
      Uri.parse('$baseUrl/reports/'),
      headers: _headers,
    );
    if (res.statusCode != 200) {
      throw Exception('Failed to list reports');
    }
    return jsonDecode(res.body);
  }

  // ── HEALTH CHECK ──────────────────────────────────────

  static Future<Map<String, dynamic>> healthCheck() async {
    final res = await http.get(Uri.parse('$baseUrl/health'));
    return jsonDecode(res.body);
  }

  // ── LOGOUT ────────────────────────────────────────────

  static Future<void> logout() async {
    _token = null;
    await AuthManager.logout();
  }
}