import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'results_screen.dart';
import '../services/api_service.dart';

class AssessmentHistoryScreen extends StatefulWidget {
  const AssessmentHistoryScreen({super.key});

  @override
  State<AssessmentHistoryScreen> createState() =>
      _AssessmentHistoryScreenState();
}

class _AssessmentHistoryScreenState extends State<AssessmentHistoryScreen> {
  List<Map<String, dynamic>> _assessments = [];
  bool _isLoading = true;
  String? _errorMessage;
  String? _filterType;

  @override
  void initState() {
    super.initState();
    _loadAssessments();
  }

  Future<void> _loadAssessments() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final result = await ApiService.getAssessments(
        limit: 50,
        assessmentType: _filterType,
      );

      final List<dynamic> items = result['assessments'] ?? result['items'] ?? [];
      setState(() {
        _assessments =
            items.map<Map<String, dynamic>>((a) => Map<String, dynamic>.from(a)).toList();
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _isLoading = false;
        _errorMessage =
            'Failed to load history: ${e.toString().replaceAll('Exception: ', '')}';
      });
    }
  }

  Future<void> _deleteAssessment(String id, int index) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Delete Assessment'),
        content:
            const Text('Are you sure you want to delete this assessment?'),
        actions: [
          TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: const Text('Cancel')),
          TextButton(
              onPressed: () => Navigator.pop(context, true),
              child:
                  const Text('Delete', style: TextStyle(color: Colors.red))),
        ],
      ),
    );

    if (confirmed == true) {
      try {
        await ApiService.deleteAssessment(id);
        setState(() => _assessments.removeAt(index));
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
              content: Text('Assessment deleted'),
              backgroundColor: Colors.green),
        );
      } catch (e) {
        if (!mounted) return;
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
              content: Text('Delete failed: ${e.toString()}'),
              backgroundColor: Colors.red),
        );
      }
    }
  }

  void _viewAssessment(Map<String, dynamic> assessment) async {
    final id = assessment['id'] ?? assessment['_id'];
    if (id == null) return;

    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (_) => const Center(child: CircularProgressIndicator()),
    );

    try {
      final detail = await ApiService.getAssessment(id.toString());
      if (!mounted) return;
      Navigator.pop(context); // dismiss loading
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ResultsScreen(assessmentResult: detail),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      Navigator.pop(context);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
            content: Text('Failed to load assessment: ${e.toString()}'),
            backgroundColor: Colors.red),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      appBar: AppBar(
        backgroundColor: const Color(0xFF1A5276),
        title: const Text('Assessment History',
            style: TextStyle(color: Colors.white)),
        iconTheme: const IconThemeData(color: Colors.white),
      ),
      body: Column(
        children: [
          _buildFilterChips(),
          Expanded(child: _buildBody()),
        ],
      ),
    );
  }

  Widget _buildFilterChips() {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 16),
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: Row(
          children: [
            _filterChip('All', null),
            const SizedBox(width: 8),
            _filterChip('Combined', 'combined'),
            const SizedBox(width: 8),
            _filterChip('Symptoms', 'symptoms'),
            const SizedBox(width: 8),
            _filterChip('Sound', 'sound'),
          ],
        ),
      ),
    );
  }

  Widget _filterChip(String label, String? type) {
    final isSelected = _filterType == type;
    return FilterChip(
      label: Text(label),
      selected: isSelected,
      onSelected: (_) {
        setState(() => _filterType = type);
        _loadAssessments();
      },
      backgroundColor: Colors.white,
      selectedColor: const Color(0xFF1A5276),
      labelStyle: TextStyle(
          color: isSelected ? Colors.white : const Color(0xFF1A5276),
          fontWeight: FontWeight.w500),
      checkmarkColor: Colors.white,
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(
        child: CircularProgressIndicator(color: Color(0xFF1A5276)),
      );
    }

    if (_errorMessage != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(30),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.error_outline, size: 60, color: Colors.red),
              const SizedBox(height: 16),
              Text(_errorMessage!, textAlign: TextAlign.center),
              const SizedBox(height: 20),
              ElevatedButton(
                  onPressed: _loadAssessments, child: const Text('Retry')),
            ],
          ),
        ),
      );
    }

    if (_assessments.isEmpty) {
      return const Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.history, size: 60, color: Colors.grey),
            SizedBox(height: 16),
            Text('No assessments yet',
                style: TextStyle(fontSize: 18, color: Colors.grey)),
            SizedBox(height: 8),
            Text('Complete an analysis to see it here',
                style: TextStyle(color: Colors.grey)),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadAssessments,
      child: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: _assessments.length,
        itemBuilder: (context, index) =>
            _buildAssessmentCard(_assessments[index], index),
      ),
    );
  }

  Widget _buildAssessmentCard(Map<String, dynamic> assessment, int index) {
    final type = assessment['assessment_type'] ?? 'unknown';
    final riskScore =
        (assessment['overall_risk_score'] as num?)?.toDouble() ?? 0.0;
    final riskLevel = assessment['overall_risk_level'] ?? 'UNKNOWN';
    final createdAt = assessment['created_at'] ?? '';
    final id = assessment['id'] ?? assessment['_id'] ?? '';

    String dateStr = '';
    if (createdAt.isNotEmpty) {
      try {
        final dt = DateTime.parse(createdAt);
        dateStr = DateFormat('MMM d, yyyy  h:mm a').format(dt);
      } catch (_) {
        dateStr = createdAt;
      }
    }

    Color riskColor;
    if (riskScore < 30) {
      riskColor = Colors.green;
    } else if (riskScore < 55) {
      riskColor = Colors.orange;
    } else if (riskScore < 80) {
      riskColor = const Color(0xFFE74C3C);
    } else {
      riskColor = Colors.red.shade900;
    }

    IconData typeIcon;
    switch (type) {
      case 'combined':
        typeIcon = Icons.merge_type;
        break;
      case 'symptoms':
        typeIcon = Icons.checklist;
        break;
      case 'sound':
        typeIcon = Icons.mic;
        break;
      default:
        typeIcon = Icons.assessment;
    }

    return Dismissible(
      key: Key(id.toString()),
      direction: DismissDirection.endToStart,
      background: Container(
        alignment: Alignment.centerRight,
        padding: const EdgeInsets.only(right: 20),
        margin: const EdgeInsets.only(bottom: 12),
        decoration: BoxDecoration(
          color: Colors.red,
          borderRadius: BorderRadius.circular(16),
        ),
        child: const Icon(Icons.delete, color: Colors.white),
      ),
      confirmDismiss: (_) async {
        await _deleteAssessment(id.toString(), index);
        return false; // We handle removal manually
      },
      child: GestureDetector(
        onTap: () => _viewAssessment(assessment),
        child: Container(
          margin: const EdgeInsets.only(bottom: 12),
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(16),
            boxShadow: [
              BoxShadow(
                  color: Colors.grey.withOpacity(0.1), blurRadius: 10)
            ],
          ),
          child: Row(
            children: [
              Container(
                width: 55,
                height: 55,
                decoration: BoxDecoration(
                  color: riskColor.withOpacity(0.1),
                  borderRadius: BorderRadius.circular(14),
                ),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text('${riskScore.toInt()}%',
                        style: TextStyle(
                            color: riskColor,
                            fontWeight: FontWeight.bold,
                            fontSize: 16)),
                    Text('risk',
                        style: TextStyle(
                            color: riskColor, fontSize: 10)),
                  ],
                ),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(typeIcon, size: 16, color: const Color(0xFF1A5276)),
                        const SizedBox(width: 6),
                        Text(
                          '${type[0].toUpperCase()}${type.substring(1)} Assessment',
                          style: const TextStyle(
                              fontWeight: FontWeight.bold, fontSize: 15),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(dateStr,
                        style: TextStyle(
                            color: Colors.grey.shade500, fontSize: 12)),
                    const SizedBox(height: 4),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 8, vertical: 2),
                      decoration: BoxDecoration(
                        color: riskColor.withOpacity(0.1),
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: Text(
                        '$riskLevel Risk',
                        style: TextStyle(
                            color: riskColor,
                            fontSize: 11,
                            fontWeight: FontWeight.w600),
                      ),
                    ),
                  ],
                ),
              ),
              const Icon(Icons.chevron_right, color: Colors.grey),
            ],
          ),
        ),
      ),
    );
  }
}
