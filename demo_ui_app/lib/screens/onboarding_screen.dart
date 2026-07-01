import 'package:flutter/material.dart';
import 'auth_screen.dart';

class OnboardingScreen extends StatefulWidget {
  const OnboardingScreen({super.key});

  @override
  State<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends State<OnboardingScreen> {
  final PageController _pageController = PageController();
  int _currentPage = 0;

  final List<OnboardingData> _pages = [
    OnboardingData(
      icon: Icons.air,
      title: 'Welcome to COPD Detection',
      subtitle: 'AI-Powered Respiratory Health Screening',
      description: 'This app uses advanced Deep Belief Network (DBN) technology with 98.56% accuracy to help detect early signs of Chronic Obstructive Pulmonary Disease (COPD).',
      color: const Color(0xFF1A5276),
    ),
    OnboardingData(
      icon: Icons.checklist_rounded,
      title: 'Step 1: Enter Symptoms',
      subtitle: 'Tell us how you feel',
      description: 'Answer simple questions about your respiratory symptoms like shortness of breath, cough, wheezing, and your smoking history.',
      color: const Color(0xFF27AE60),
      tips: ['Be honest about your symptoms', 'Rate severity from 0 to 3', 'Include smoking history'],
    ),
    OnboardingData(
      icon: Icons.mic,
      title: 'Step 2: Record Breathing',
      subtitle: 'Let us listen to your lungs',
      description: 'Record 10-15 seconds of your breathing sounds. Our AI analyzes patterns like wheezing, crackles, and abnormal sounds.',
      color: const Color(0xFFE74C3C),
      tips: ['Find a quiet room', 'Hold phone near chest', 'Breathe normally'],
    ),
    OnboardingData(
      icon: Icons.assessment,
      title: 'Step 3: Get Results',
      subtitle: 'Understand your risk level',
      description: 'Receive a comprehensive COPD risk assessment with personalized recommendations. Download a PDF report to share with your doctor.',
      color: const Color(0xFF9B59B6),
    ),
    OnboardingData(
      icon: Icons.favorite,
      title: 'Important Disclaimer',
      subtitle: 'For screening purposes only',
      description: 'This app is designed for early screening and awareness. It is NOT a replacement for professional medical diagnosis. Always consult a qualified healthcare provider.',
      color: const Color(0xFFF39C12),
      isWarning: true,
    ),
  ];

  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }

  void _completeOnboarding() {
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(builder: (_) => const AuthScreen()),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: Column(
          children: [
            Align(
              alignment: Alignment.topRight,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: TextButton(
                  onPressed: _completeOnboarding,
                  child: Text(
                    _currentPage == _pages.length - 1 ? '' : 'Skip',
                    style: const TextStyle(color: Colors.grey, fontSize: 16),
                  ),
                ),
              ),
            ),
            Expanded(
              child: PageView.builder(
                controller: _pageController,
                itemCount: _pages.length,
                onPageChanged: (index) => setState(() => _currentPage = index),
                itemBuilder: (context, index) => _buildPage(_pages[index]),
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 20),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: List.generate(
                  _pages.length,
                  (index) => AnimatedContainer(
                    duration: const Duration(milliseconds: 300),
                    margin: const EdgeInsets.symmetric(horizontal: 4),
                    width: _currentPage == index ? 24 : 8,
                    height: 8,
                    decoration: BoxDecoration(
                      color: _currentPage == index ? _pages[index].color : Colors.grey.shade300,
                      borderRadius: BorderRadius.circular(4),
                    ),
                  ),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(20),
              child: Row(
                children: [
                  if (_currentPage > 0)
                    Expanded(
                      child: OutlinedButton(
                        onPressed: () {
                          _pageController.previousPage(
                            duration: const Duration(milliseconds: 300),
                            curve: Curves.easeInOut,
                          );
                        },
                        style: OutlinedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(vertical: 16),
                          side: BorderSide(color: _pages[_currentPage].color),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                        ),
                        child: Text('Previous', style: TextStyle(color: _pages[_currentPage].color)),
                      ),
                    ),
                  if (_currentPage > 0) const SizedBox(width: 16),
                  Expanded(
                    child: ElevatedButton(
                      onPressed: () {
                        if (_currentPage < _pages.length - 1) {
                          _pageController.nextPage(
                            duration: const Duration(milliseconds: 300),
                            curve: Curves.easeInOut,
                          );
                        } else {
                          _completeOnboarding();
                        }
                      },
                      style: ElevatedButton.styleFrom(
                        backgroundColor: _pages[_currentPage].color,
                        padding: const EdgeInsets.symmetric(vertical: 16),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      child: Text(
                        _currentPage == _pages.length - 1 ? 'Get Started' : 'Next',
                        style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.bold),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildPage(OnboardingData data) {
    return SingleChildScrollView(
      padding: const EdgeInsets.symmetric(horizontal: 30),
      child: Column(
        children: [
          const SizedBox(height: 20),
          Container(
            width: 120,
            height: 120,
            decoration: BoxDecoration(
              color: data.color.withOpacity(0.1),
              shape: BoxShape.circle,
            ),
            child: Icon(data.icon, size: 60, color: data.color),
          ),
          const SizedBox(height: 30),
          Text(
            data.title,
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold, color: data.color),
          ),
          const SizedBox(height: 10),
          Text(
            data.subtitle,
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 16, color: Colors.grey[600], fontWeight: FontWeight.w500),
          ),
          const SizedBox(height: 20),
          Container(
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: data.isWarning ? Colors.orange.withOpacity(0.1) : Colors.grey.shade50,
              borderRadius: BorderRadius.circular(16),
              border: data.isWarning ? Border.all(color: Colors.orange.withOpacity(0.3)) : null,
            ),
            child: Column(
              children: [
                if (data.isWarning)
                  const Padding(
                    padding: EdgeInsets.only(bottom: 12),
                    child: Icon(Icons.warning_amber, color: Colors.orange, size: 40),
                  ),
                Text(
                  data.description,
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 15, color: data.isWarning ? Colors.orange.shade800 : Colors.grey[700], height: 1.6),
                ),
              ],
            ),
          ),
          if (data.tips != null && data.tips!.isNotEmpty) ...[
            const SizedBox(height: 20),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: data.color.withOpacity(0.05),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: data.color.withOpacity(0.2)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(Icons.lightbulb, color: data.color, size: 20),
                      const SizedBox(width: 8),
                      Text('Tips:', style: TextStyle(fontWeight: FontWeight.bold, color: data.color, fontSize: 14)),
                    ],
                  ),
                  const SizedBox(height: 10),
                  ...data.tips!.map((tip) => Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Row(
                      children: [
                        Icon(Icons.check_circle, color: data.color, size: 16),
                        const SizedBox(width: 8),
                        Expanded(child: Text(tip, style: TextStyle(fontSize: 13, color: Colors.grey[700]))),
                      ],
                    ),
                  )),
                ],
              ),
            ),
          ],
          const SizedBox(height: 20),
        ],
      ),
    );
  }
}

class OnboardingData {
  final IconData icon;
  final String title;
  final String subtitle;
  final String description;
  final Color color;
  final List<String>? tips;
  final bool isWarning;

  OnboardingData({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.description,
    required this.color,
    this.tips,
    this.isWarning = false,
  });
}
