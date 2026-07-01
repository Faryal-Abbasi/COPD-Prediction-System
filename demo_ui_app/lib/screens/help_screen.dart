import 'package:flutter/material.dart';

class HelpScreen extends StatelessWidget {
  const HelpScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Help & Guide', style: TextStyle(color: Colors.white)),
        backgroundColor: const Color(0xFF1A5276),
        iconTheme: const IconThemeData(color: Colors.white),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildSection(
              icon: Icons.info_outline,
              title: 'About COPD',
              content: 'Chronic Obstructive Pulmonary Disease (COPD) is a chronic inflammatory lung disease that causes obstructed airflow from the lungs. Symptoms include breathing difficulty, cough, mucus production, and wheezing.',
            ),
            _buildSection(
              icon: Icons.psychology,
              title: 'How Our AI Works',
              content: 'Our app uses a Deep Belief Network (DBN) trained on respiratory sound recordings. It analyzes audio patterns to detect abnormalities associated with COPD with 98.56% accuracy.',
            ),
            _buildSection(
              icon: Icons.checklist,
              title: 'Symptom Assessment',
              content: 'Rate your symptoms on a scale of 0-3:\n• 0 = No symptoms\n• 1 = Mild\n• 2 = Moderate\n• 3 = Severe\n\nInclude information about smoking history and exposure to lung irritants.',
            ),
            _buildSection(
              icon: Icons.mic,
              title: 'Recording Tips',
              content: '• Find a quiet room\n• Hold phone 10-15 cm from chest\n• Breathe normally for 10-15 seconds\n• Take deep breaths slowly\n• Avoid talking during recording',
            ),
            _buildSection(
              icon: Icons.assessment,
              title: 'Understanding Results',
              content: 'Risk Levels:\n• Minimal (0-20%): Low concern\n• Low (20-40%): Monitor symptoms\n• Moderate (40-60%): Consult doctor\n• High (60%+): Seek medical attention',
            ),
            _buildSection(
              icon: Icons.warning,
              title: 'Important Disclaimer',
              content: 'This app is for screening purposes only and is NOT a substitute for professional medical diagnosis. Always consult a qualified healthcare provider for proper evaluation and treatment.',
              isWarning: true,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSection({
    required IconData icon,
    required String title,
    required String content,
    bool isWarning = false,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 20),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isWarning ? Colors.orange.withOpacity(0.1) : Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: isWarning ? Border.all(color: Colors.orange.withOpacity(0.3)) : null,
        boxShadow: isWarning ? null : [BoxShadow(color: Colors.grey.withOpacity(0.1), blurRadius: 10)],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, color: isWarning ? Colors.orange : const Color(0xFF1A5276), size: 24),
              const SizedBox(width: 10),
              Text(title, style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: isWarning ? Colors.orange : const Color(0xFF1A5276))),
            ],
          ),
          const SizedBox(height: 12),
          Text(content, style: TextStyle(fontSize: 14, color: isWarning ? Colors.orange.shade800 : Colors.grey[700], height: 1.5)),
        ],
      ),
    );
  }
}
