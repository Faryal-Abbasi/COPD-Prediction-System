// COPD Detection - AI-Powered Respiratory Health Screening

import 'package:flutter/material.dart';
import 'screens/splash_screen.dart';
import 'services/api_service.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await ApiService.loadToken();
  runApp(const COPDApp());
}

class COPDApp extends StatelessWidget {
  const COPDApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'COPD Detection',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        primarySwatch: Colors.blue,
        fontFamily: 'Roboto',
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF1A5276),
          brightness: Brightness.light,
        ),
      ),
      home: const SplashScreen(),
    );
  }
}
