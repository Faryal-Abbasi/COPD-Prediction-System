import 'package:flutter/material.dart';
import 'recording_screen.dart';
import '../services/api_service.dart';

class SymptomScreen extends StatefulWidget {
  const SymptomScreen({super.key});

  @override
  State<SymptomScreen> createState() => _SymptomScreenState();
}

class _SymptomScreenState extends State<SymptomScreen> {
  int _currentStep = 0;
  static const int _totalSteps = 4;

  // Demographics
  final _ageController = TextEditingController(text: '');
  int _gender = 1; // 0=Female, 1=Male

  // Smoking & History
  int _smoking = 0; // 0=Never, 1=Former, 2=Current
  double _packHistory = 0; // Pack-years

  // Clinical Scores
  double _catScore = 10; // COPD Assessment Test (0-40)
  double _hadScore = 7; // Hospital Anxiety & Depression (0-42)

  // Comorbidities
  bool _diabetes = false;
  bool _muscular = false;
  bool _hypertension = false;
  bool _atrialFib = false;
  bool _ihd = false;

  bool _isSubmitting = false;

  @override
  void initState() {
    super.initState();
    _loadProfileData();
  }

  void _loadProfileData() async {
    try {
      final data = await ApiService.getProfile();
      setState(() {
        final age = data['age'];
        if (age != null) _ageController.text = age.toString();
        final gender = data['gender'];
        if (gender == 'female') {
          _gender = 0;
        } else {
          _gender = 1;
        }
      });
    } catch (_) {
      // Keep defaults
    }
  }

  @override
  void dispose() {
    _ageController.dispose();
    super.dispose();
  }

  Map<String, dynamic> get _symptomsData => {
        'age': int.tryParse(_ageController.text) ?? 50,
        'pack_history': _packHistory,
        'cat_score': _catScore,
        'had_score': _hadScore,
        'gender': _gender,
        'smoking': _smoking,
        'diabetes': _diabetes ? 1 : 0,
        'muscular': _muscular ? 1 : 0,
        'hypertension': _hypertension ? 1 : 0,
        'atrial_fib': _atrialFib ? 1 : 0,
        'ihd': _ihd ? 1 : 0,
      };

  void _submitSymptoms() async {
    setState(() => _isSubmitting = true);
    try {
      // Navigate to recording screen with symptoms data for combined assessment
      if (!mounted) return;
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => RecordingScreen(symptomsData: _symptomsData),
        ),
      );
    } finally {
      setState(() => _isSubmitting = false);
    }
  }

  void _submitSymptomsOnly() async {
    setState(() => _isSubmitting = true);
    try {
      final result = await ApiService.predictSymptoms(_symptomsData);
      if (!mounted) return;
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => RecordingScreen(
            symptomsData: _symptomsData,
            skipRecording: true,
            symptomResult: result,
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Failed: ${e.toString().replaceAll('Exception: ', '')}'),
          backgroundColor: Colors.red,
        ),
      );
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Symptom Assessment',
            style: TextStyle(color: Colors.white)),
        backgroundColor: const Color(0xFF1A5276),
        iconTheme: const IconThemeData(color: Colors.white),
      ),
      body: Column(
        children: [
          // Progress indicator
          Container(
            padding: const EdgeInsets.all(16),
            color: const Color(0xFF1A5276).withOpacity(0.1),
            child: Column(
              children: [
                Row(
                  children: [
                    for (int i = 0; i < _totalSteps; i++) ...[
                      Expanded(
                        child: Container(
                          height: 6,
                          decoration: BoxDecoration(
                            color: i <= _currentStep
                                ? const Color(0xFF1A5276)
                                : Colors.grey.shade300,
                            borderRadius: BorderRadius.circular(3),
                          ),
                        ),
                      ),
                      if (i < _totalSteps - 1) const SizedBox(width: 8),
                    ],
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  'Step ${_currentStep + 1} of $_totalSteps',
                  style: TextStyle(color: Colors.grey[600], fontSize: 12),
                ),
              ],
            ),
          ),

          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: _buildCurrentStep(),
            ),
          ),

          // Navigation buttons
          Padding(
            padding: const EdgeInsets.all(20),
            child: Row(
              children: [
                if (_currentStep > 0)
                  Expanded(
                    child: OutlinedButton(
                      onPressed: () => setState(() => _currentStep--),
                      style: OutlinedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(vertical: 16),
                        side: const BorderSide(color: Color(0xFF1A5276)),
                        shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12)),
                      ),
                      child: const Text('Previous'),
                    ),
                  ),
                if (_currentStep > 0) const SizedBox(width: 16),
                Expanded(
                  child: ElevatedButton(
                    onPressed: _isSubmitting
                        ? null
                        : () {
                            if (_currentStep < _totalSteps - 1) {
                              setState(() => _currentStep++);
                            } else {
                              _submitSymptoms();
                            }
                          },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF1A5276),
                      padding: const EdgeInsets.symmetric(vertical: 16),
                      shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12)),
                    ),
                    child: _isSubmitting
                        ? const SizedBox(
                            width: 24,
                            height: 24,
                            child:
                                CircularProgressIndicator(color: Colors.white, strokeWidth: 2))
                        : Text(
                            _currentStep < _totalSteps - 1
                                ? 'Next'
                                : 'Continue to Recording',
                            style: const TextStyle(
                                color: Colors.white,
                                fontWeight: FontWeight.bold),
                          ),
                  ),
                ),
              ],
            ),
          ),
          // Skip recording option on last step
          if (_currentStep == _totalSteps - 1)
            Padding(
              padding: const EdgeInsets.only(bottom: 16, left: 20, right: 20),
              child: TextButton(
                onPressed: _isSubmitting ? null : _submitSymptomsOnly,
                child: const Text('Skip Recording - Symptoms Only',
                    style: TextStyle(color: Color(0xFF2874A6))),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildCurrentStep() {
    switch (_currentStep) {
      case 0:
        return _buildDemographics();
      case 1:
        return _buildSmokingHistory();
      case 2:
        return _buildClinicalScores();
      case 3:
        return _buildComorbidities();
      default:
        return const SizedBox.shrink();
    }
  }

  // ── Step 1: Demographics ──────────────────────────────

  Widget _buildDemographics() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Patient Information',
            style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: Color(0xFF1A5276))),
        const SizedBox(height: 8),
        Text('Basic demographic information',
            style: TextStyle(color: Colors.grey[600])),
        const SizedBox(height: 24),
        _buildCard(
          icon: Icons.cake,
          title: 'Age',
          child: TextFormField(
            controller: _ageController,
            keyboardType: TextInputType.number,
            decoration: InputDecoration(
              hintText: 'Enter your age',
              border:
                  OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
              filled: true,
              fillColor: Colors.grey.shade50,
              suffixText: 'years',
            ),
          ),
        ),
        const SizedBox(height: 16),
        _buildCard(
          icon: Icons.person,
          title: 'Gender',
          child: Row(
            children: [
              Expanded(
                child: _buildChoiceButton('Female', 0, _gender,
                    (v) => setState(() => _gender = v), Icons.female),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _buildChoiceButton('Male', 1, _gender,
                    (v) => setState(() => _gender = v), Icons.male),
              ),
            ],
          ),
        ),
      ],
    );
  }

  // ── Step 2: Smoking History ───────────────────────────

  Widget _buildSmokingHistory() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Smoking History',
            style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: Color(0xFF1A5276))),
        const SizedBox(height: 8),
        Text('Smoking is a major risk factor for COPD',
            style: TextStyle(color: Colors.grey[600])),
        const SizedBox(height: 24),
        _buildCard(
          icon: Icons.smoking_rooms,
          title: 'Smoking Status',
          child: Column(
            children: [
              _buildRadioTile('Never Smoked', 0, _smoking,
                  (v) => setState(() => _smoking = v!)),
              _buildRadioTile('Former Smoker', 1, _smoking,
                  (v) => setState(() => _smoking = v!)),
              _buildRadioTile('Current Smoker', 2, _smoking,
                  (v) => setState(() => _smoking = v!)),
            ],
          ),
        ),
        if (_smoking > 0) ...[
          const SizedBox(height: 16),
          _buildCard(
            icon: Icons.history,
            title: 'Pack-Years History',
            subtitle:
                'Pack-years = (packs per day) × (years smoked)',
            child: Column(
              children: [
                Slider(
                  value: _packHistory,
                  min: 0,
                  max: 100,
                  divisions: 100,
                  label: '${_packHistory.round()} pack-years',
                  onChanged: (v) => setState(() => _packHistory = v),
                  activeColor: const Color(0xFF1A5276),
                ),
                Text('${_packHistory.round()} pack-years',
                    style: const TextStyle(
                        fontSize: 20, fontWeight: FontWeight.bold)),
              ],
            ),
          ),
        ],
      ],
    );
  }

  // ── Step 3: Clinical Scores ───────────────────────────

  Widget _buildClinicalScores() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Clinical Scores',
            style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: Color(0xFF1A5276))),
        const SizedBox(height: 8),
        Text('Standardized assessment scores',
            style: TextStyle(color: Colors.grey[600])),
        const SizedBox(height: 24),
        _buildCard(
          icon: Icons.assessment,
          title: 'CAT Score (0-40)',
          subtitle:
              'COPD Assessment Test — measures impact of COPD on daily life.\n'
              '0-10: Low impact  |  11-20: Medium  |  21-30: High  |  31-40: Very high',
          child: Column(
            children: [
              Slider(
                value: _catScore,
                min: 0,
                max: 40,
                divisions: 40,
                label: _catScore.round().toString(),
                onChanged: (v) => setState(() => _catScore = v),
                activeColor: _catScore < 10
                    ? Colors.green
                    : _catScore < 20
                        ? Colors.orange
                        : Colors.red,
              ),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('0', style: TextStyle(fontSize: 12)),
                  Text('${_catScore.round()}',
                      style: TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.bold,
                          color: _catScore < 10
                              ? Colors.green
                              : _catScore < 20
                                  ? Colors.orange
                                  : Colors.red)),
                  const Text('40', style: TextStyle(fontSize: 12)),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        _buildCard(
          icon: Icons.psychology,
          title: 'HAD Score (0-42)',
          subtitle:
              'Hospital Anxiety and Depression Scale.\n'
              '0-7: Normal  |  8-10: Borderline  |  11-21: Abnormal',
          child: Column(
            children: [
              Slider(
                value: _hadScore,
                min: 0,
                max: 42,
                divisions: 42,
                label: _hadScore.round().toString(),
                onChanged: (v) => setState(() => _hadScore = v),
                activeColor: _hadScore < 8
                    ? Colors.green
                    : _hadScore < 11
                        ? Colors.orange
                        : Colors.red,
              ),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text('0', style: TextStyle(fontSize: 12)),
                  Text('${_hadScore.round()}',
                      style: TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.bold,
                          color: _hadScore < 8
                              ? Colors.green
                              : _hadScore < 11
                                  ? Colors.orange
                                  : Colors.red)),
                  const Text('42', style: TextStyle(fontSize: 12)),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }

  // ── Step 4: Comorbidities ─────────────────────────────

  Widget _buildComorbidities() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Medical History',
            style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
                color: Color(0xFF1A5276))),
        const SizedBox(height: 8),
        Text('Do you have any of these conditions?',
            style: TextStyle(color: Colors.grey[600])),
        const SizedBox(height: 24),
        _buildCard(
          icon: Icons.medical_information,
          title: 'Comorbidities',
          child: Column(
            children: [
              _buildSwitchTile('Diabetes', Icons.bloodtype, _diabetes,
                  (v) => setState(() => _diabetes = v)),
              const Divider(height: 1),
              _buildSwitchTile(
                  'Muscular Disease',
                  Icons.fitness_center,
                  _muscular,
                  (v) => setState(() => _muscular = v)),
              const Divider(height: 1),
              _buildSwitchTile(
                  'Hypertension',
                  Icons.monitor_heart,
                  _hypertension,
                  (v) => setState(() => _hypertension = v)),
              const Divider(height: 1),
              _buildSwitchTile(
                  'Atrial Fibrillation',
                  Icons.heart_broken,
                  _atrialFib,
                  (v) => setState(() => _atrialFib = v)),
              const Divider(height: 1),
              _buildSwitchTile(
                  'Ischemic Heart Disease (IHD)',
                  Icons.favorite,
                  _ihd,
                  (v) => setState(() => _ihd = v)),
            ],
          ),
        ),
        const SizedBox(height: 24),
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.blue.withOpacity(0.1),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: Colors.blue.withOpacity(0.3)),
          ),
          child: const Row(
            children: [
              Icon(Icons.info_outline, color: Colors.blue),
              SizedBox(width: 12),
              Expanded(
                child: Text(
                  'Next, you will record your breathing sounds for AI analysis. You can also skip recording for symptoms-only prediction.',
                  style: TextStyle(color: Colors.blue),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  // ── Reusable Widgets ──────────────────────────────────

  Widget _buildCard({
    required IconData icon,
    required String title,
    String? subtitle,
    required Widget child,
  }) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        boxShadow: [
          BoxShadow(color: Colors.grey.withOpacity(0.1), blurRadius: 10)
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, color: const Color(0xFF1A5276), size: 22),
              const SizedBox(width: 10),
              Expanded(
                child: Text(title,
                    style: const TextStyle(
                        fontSize: 16, fontWeight: FontWeight.w600)),
              ),
            ],
          ),
          if (subtitle != null) ...[
            const SizedBox(height: 8),
            Text(subtitle,
                style: TextStyle(color: Colors.grey[600], fontSize: 12)),
          ],
          const SizedBox(height: 16),
          child,
        ],
      ),
    );
  }

  Widget _buildChoiceButton(
      String label, int value, int groupValue, ValueChanged<int> onChanged, IconData icon) {
    final selected = value == groupValue;
    return GestureDetector(
      onTap: () => onChanged(value),
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 16),
        decoration: BoxDecoration(
          color: selected
              ? const Color(0xFF1A5276).withOpacity(0.1)
              : Colors.grey.shade50,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: selected ? const Color(0xFF1A5276) : Colors.grey.shade300,
            width: selected ? 2 : 1,
          ),
        ),
        child: Column(
          children: [
            Icon(icon,
                color: selected ? const Color(0xFF1A5276) : Colors.grey,
                size: 28),
            const SizedBox(height: 8),
            Text(label,
                style: TextStyle(
                  fontWeight: selected ? FontWeight.bold : FontWeight.normal,
                  color: selected ? const Color(0xFF1A5276) : Colors.grey[700],
                )),
          ],
        ),
      ),
    );
  }

  Widget _buildRadioTile(
      String label, int value, int groupValue, ValueChanged<int?> onChanged) {
    return RadioListTile<int>(
      title: Text(label),
      value: value,
      groupValue: groupValue,
      onChanged: onChanged,
      activeColor: const Color(0xFF1A5276),
      contentPadding: EdgeInsets.zero,
    );
  }

  Widget _buildSwitchTile(
      String label, IconData icon, bool value, ValueChanged<bool> onChanged) {
    return SwitchListTile(
      title: Row(
        children: [
          Icon(icon, size: 20, color: const Color(0xFF1A5276)),
          const SizedBox(width: 10),
          Text(label, style: const TextStyle(fontSize: 14)),
        ],
      ),
      value: value,
      onChanged: onChanged,
      activeColor: const Color(0xFF1A5276),
      contentPadding: EdgeInsets.zero,
    );
  }
}
