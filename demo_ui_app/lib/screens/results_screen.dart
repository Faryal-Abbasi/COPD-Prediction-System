import 'package:flutter/material.dart';
import 'home_screen.dart';
import 'doctors_screen.dart';
import '../services/api_service.dart';

class ResultsScreen extends StatefulWidget {
  final Map<String, dynamic> assessmentResult;

  const ResultsScreen({super.key, required this.assessmentResult});

  @override
  State<ResultsScreen> createState() => _ResultsScreenState();
}

class _ResultsScreenState extends State<ResultsScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _animController;
  late Animation<double> _scaleAnim;
  bool _isGeneratingReport = false;
  String? _reportId;

  Map<String, dynamic> get _result => widget.assessmentResult;
  String get _assessmentId => _result['id'] ?? '';
  String get _assessmentType => _result['assessment_type'] ?? 'unknown';
  double get _riskScore =>
      (_result['overall_risk_score'] as num?)?.toDouble() ?? 0.0;
  String get _riskLevel => _result['overall_risk_level'] ?? 'UNKNOWN';

  Map<String, dynamic>? get _symptomsResult =>
      _result['symptoms_result'] as Map<String, dynamic>?;
  Map<String, dynamic>? get _soundResult =>
      _result['sound_result'] as Map<String, dynamic>?;
  Map<String, dynamic>? get _combinedResult =>
      _result['combined_result'] as Map<String, dynamic>?;

  List<String> get _recommendations {
    // Try combined result first
    if (_combinedResult != null &&
        _combinedResult!['recommendations'] != null) {
      return List<String>.from(_combinedResult!['recommendations']);
    }
    // Then symptoms result
    if (_symptomsResult != null &&
        _symptomsResult!['recommendations'] != null) {
      return List<String>.from(_symptomsResult!['recommendations']);
    }
    return ['Consult a healthcare provider for proper evaluation.'];
  }

  @override
  void initState() {
    super.initState();
    _animController = AnimationController(
        duration: const Duration(milliseconds: 800), vsync: this);
    _scaleAnim = Tween<double>(begin: 0.0, end: 1.0).animate(
      CurvedAnimation(parent: _animController, curve: Curves.elasticOut),
    );
    _animController.forward();
  }

  @override
  void dispose() {
    _animController.dispose();
    super.dispose();
  }

  Color get _riskColor {
    if (_riskScore < 30) return Colors.green;
    if (_riskScore < 55) return Colors.orange;
    if (_riskScore < 80) return const Color(0xFFE74C3C);
    return Colors.red.shade900;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      appBar: AppBar(
        backgroundColor: const Color(0xFF1A5276),
        elevation: 0,
        title: const Text('Analysis Results',
            style: TextStyle(color: Colors.white)),
        iconTheme: const IconThemeData(color: Colors.white),
      ),
      body: SingleChildScrollView(
        child: Column(
          children: [
            _buildResultHeader(),
            Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                children: [
                  _buildAssessmentTypeCard(),
                  const SizedBox(height: 20),
                  if (_symptomsResult != null) ...[
                    _buildSymptomsAnalysis(),
                    const SizedBox(height: 20),
                  ],
                  if (_soundResult != null) ...[
                    _buildSoundAnalysis(),
                    const SizedBox(height: 20),
                  ],
                  _buildRecommendations(),
                  const SizedBox(height: 20),
                  _buildActionButtons(),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildResultHeader() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(30),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [const Color(0xFF1A5276), _riskColor.withOpacity(0.8)],
        ),
        borderRadius: const BorderRadius.only(
          bottomLeft: Radius.circular(40),
          bottomRight: Radius.circular(40),
        ),
      ),
      child: Column(
        children: [
          ScaleTransition(
            scale: _scaleAnim,
            child: Container(
              width: 160,
              height: 160,
              decoration: BoxDecoration(
                color: Colors.white,
                shape: BoxShape.circle,
                boxShadow: [
                  BoxShadow(
                      color: Colors.black.withOpacity(0.2), blurRadius: 20)
                ],
              ),
              child: Stack(
                alignment: Alignment.center,
                children: [
                  SizedBox(
                    width: 140,
                    height: 140,
                    child: CircularProgressIndicator(
                      value: _riskScore / 100,
                      strokeWidth: 10,
                      backgroundColor: Colors.grey.shade200,
                      valueColor: AlwaysStoppedAnimation(_riskColor),
                    ),
                  ),
                  Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text('${_riskScore.toInt()}%',
                          style: TextStyle(
                              fontSize: 40,
                              fontWeight: FontWeight.bold,
                              color: _riskColor)),
                      Text('Risk',
                          style: TextStyle(color: Colors.grey.shade600)),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 25),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 25, vertical: 10),
            decoration: BoxDecoration(
                color: _riskColor, borderRadius: BorderRadius.circular(25)),
            child: Text('$_riskLevel RISK',
                style: const TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                    fontSize: 18,
                    letterSpacing: 2)),
          ),
        ],
      ),
    );
  }

  Widget _buildAssessmentTypeCard() {
    String typeLabel;
    IconData typeIcon;
    switch (_assessmentType) {
      case 'combined':
        typeLabel = 'COPD Assessment';
        typeIcon = Icons.assessment;
        break;
      case 'symptoms':
        typeLabel = 'Symptoms-Only Assessment';
        typeIcon = Icons.checklist;
        break;
      case 'sound':
        typeLabel = 'Breathing Sound Assessment';
        typeIcon = Icons.mic;
        break;
      default:
        typeLabel = 'Assessment';
        typeIcon = Icons.assessment;
    }

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1A5276).withOpacity(0.1),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFF1A5276).withOpacity(0.3)),
      ),
      child: Row(
        children: [
          Icon(typeIcon, color: const Color(0xFF1A5276)),
          const SizedBox(width: 12),
          Expanded(
            child: Text(typeLabel,
                style: const TextStyle(
                    fontWeight: FontWeight.w600, color: Color(0xFF1A5276))),
          ),
        ],
      ),
    );
  }

  Widget _buildSymptomsAnalysis() {
    final severity = _symptomsResult?['severity'] ?? 'N/A';
    final confidence = (_symptomsResult?['confidence'] as num?)?.toDouble();
    final classProbabilities =
        _symptomsResult?['class_probabilities'] as Map<String, dynamic>?;

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(color: Colors.grey.withOpacity(0.1), blurRadius: 15)
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.checklist, color: Color(0xFF1A5276)),
              SizedBox(width: 10),
              Text('Symptoms Analysis',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            ],
          ),
          const SizedBox(height: 20),
          _analysisItem(
            'Predicted Severity',
            severity,
            _severityProgress(severity),
            _severityColor(severity),
          ),
          if (confidence != null)
            _analysisItem(
              'Model Confidence',
              '${confidence.toStringAsFixed(1)}%',
              confidence / 100,
              Colors.blue,
            ),
          if (classProbabilities != null) ...[
            const Text('Class Probabilities:',
                style: TextStyle(
                    fontWeight: FontWeight.w500,
                    fontSize: 13,
                    color: Color(0xFF1A5276))),
            const SizedBox(height: 8),
            ...classProbabilities.entries.map((e) {
              final prob = (e.value as num).toDouble();
              return _analysisItem(
                e.key,
                '${prob.toStringAsFixed(1)}%',
                prob / 100,
                _severityColor(e.key),
              );
            }),
          ],
        ],
      ),
    );
  }

  Widget _buildSoundAnalysis() {
    final classification =
        _soundResult?['label'] ?? _soundResult?['classification'] ?? 'N/A';
    final confidence =
        (_soundResult?['confidence'] as num?)?.toDouble() ?? 0.0;
    final isAbnormal = _soundResult?['is_abnormal'] ?? false;
    final features =
        _soundResult?['features_analyzed'] as Map<String, dynamic>?;

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(color: Colors.grey.withOpacity(0.1), blurRadius: 15)
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(Icons.mic, color: Color(0xFF1A5276)),
              SizedBox(width: 10),
              Text('Sound Analysis',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            ],
          ),
          const SizedBox(height: 20),
          _analysisItem(
            'Classification',
            classification,
            isAbnormal ? 0.8 : 0.2,
            isAbnormal ? Colors.red : Colors.green,
          ),
          _analysisItem(
            'Confidence',
            '${confidence.toStringAsFixed(1)}%',
            confidence / 100,
            Colors.blue,
          ),
          if (features != null)
            ...features.entries.take(5).map((e) {
              final val = (e.value as num).toDouble();
              return _analysisItem(
                e.key.replaceAll('_', ' '),
                val.toStringAsFixed(3),
                (val.abs() / 100).clamp(0.0, 1.0),
                const Color(0xFF2874A6),
              );
            }),
        ],
      ),
    );
  }

  double _severityProgress(String severity) {
    switch (severity.toUpperCase()) {
      case 'MILD':
        return 0.25;
      case 'MODERATE':
        return 0.5;
      case 'SEVERE':
        return 0.75;
      case 'VERY SEVERE':
        return 1.0;
      default:
        return 0.1;
    }
  }

  Color _severityColor(String severity) {
    switch (severity.toUpperCase()) {
      case 'MILD':
        return Colors.green;
      case 'MODERATE':
        return Colors.orange;
      case 'SEVERE':
        return Colors.red;
      case 'VERY SEVERE':
        return Colors.red.shade900;
      default:
        return Colors.grey;
    }
  }

  Widget _analysisItem(
      String title, String value, double progress, Color color) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                  child: Text(title,
                      style: const TextStyle(fontWeight: FontWeight.w500))),
              Text(value,
                  style: TextStyle(
                      color: color,
                      fontWeight: FontWeight.bold,
                      fontSize: 12)),
            ],
          ),
          const SizedBox(height: 8),
          LinearProgressIndicator(
            value: progress.clamp(0.0, 1.0),
            backgroundColor: Colors.grey.shade200,
            valueColor: AlwaysStoppedAnimation(color),
            minHeight: 6,
            borderRadius: BorderRadius.circular(3),
          ),
        ],
      ),
    );
  }

  Widget _buildRecommendations() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.orange.shade50,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: Colors.orange.shade200),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.lightbulb, color: Colors.orange.shade700),
              const SizedBox(width: 10),
              const Text('Recommendations',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            ],
          ),
          const SizedBox(height: 15),
          ..._recommendations.map((rec) => _recommendationItem(rec)),
        ],
      ),
    );
  }

  Widget _recommendationItem(String text) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(Icons.check_circle, color: Colors.orange, size: 18),
          const SizedBox(width: 10),
          Expanded(child: Text(text, style: const TextStyle(fontSize: 14))),
        ],
      ),
    );
  }

  Widget _buildActionButtons() {
    return Column(
      children: [
        SizedBox(
          width: double.infinity,
          child: ElevatedButton.icon(
            onPressed: () => Navigator.push(context,
                MaterialPageRoute(builder: (_) => const DoctorsScreen())),
            icon: const Icon(Icons.local_hospital),
            label: const Text('Find Nearby Doctors',
                style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFF27AE60),
              foregroundColor: Colors.white,
              padding: const EdgeInsets.symmetric(vertical: 16),
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(15)),
            ),
          ),
        ),
        const SizedBox(height: 12),
        SizedBox(
          width: double.infinity,
          child: OutlinedButton.icon(
            onPressed: _isGeneratingReport ? null : _generateReport,
            icon: _isGeneratingReport
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.picture_as_pdf),
            label: Text(_isGeneratingReport
                ? 'Generating...'
                : _reportId != null
                    ? 'Report Generated'
                    : 'Generate PDF Report'),
            style: OutlinedButton.styleFrom(
              padding: const EdgeInsets.symmetric(vertical: 15),
              side: const BorderSide(color: Color(0xFF1A5276)),
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12)),
            ),
          ),
        ),
        const SizedBox(height: 12),
        SizedBox(
          width: double.infinity,
          child: TextButton(
            onPressed: () => Navigator.pushAndRemoveUntil(
              context,
              MaterialPageRoute(builder: (_) => const HomeScreen()),
              (route) => false,
            ),
            child: const Text('Back to Home'),
          ),
        ),
      ],
    );
  }

  void _generateReport() async {
    if (_assessmentId.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
            content: Text('No assessment ID available'),
            backgroundColor: Colors.red),
      );
      return;
    }

    setState(() => _isGeneratingReport = true);
    try {
      final result = await ApiService.generateReport(_assessmentId);
      setState(() {
        _reportId = result['id'];
      });
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
            content: Text('PDF report generated successfully!'),
            backgroundColor: Colors.green),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
            content: Text(
                'Report generation failed: ${e.toString().replaceAll('Exception: ', '')}'),
            backgroundColor: Colors.red),
      );
    } finally {
      if (mounted) setState(() => _isGeneratingReport = false);
    }
  }
}