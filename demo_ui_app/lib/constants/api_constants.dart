class ApiConstants {
  // For Android Emulator, use 10.0.2.2 instead of localhost
  // For iOS Simulator or real device on same WiFi, use your machine's local IP e.g. 192.168.1.x
  static const String baseUrl = 'http://192.168.252.38:8000/api';

  static const String login    = '$baseUrl/auth/login';
  static const String register = '$baseUrl/auth/register';
  static const String profile  = '$baseUrl/auth/profile';
  static const String predict  = '$baseUrl/predict/symptoms';
  static const String health   = '$baseUrl/health';
  // Add more as needed
}