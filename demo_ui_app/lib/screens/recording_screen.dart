import 'package:flutter/material.dart';
import 'dart:async';
import 'dart:typed_data';
import 'package:record/record.dart';
import 'package:http/http.dart' as http;
import 'results_screen.dart';
import '../services/api_service.dart';

class RecordingScreen extends StatefulWidget {
  final Map<String, dynamic>? symptomsData;
  final Map<String, dynamic>? symptomResult;
  final bool skipRecording;

  const RecordingScreen({
    super.key,
    this.symptomsData,
    this.symptomResult,
    this.skipRecording = false,
  });

  @override
  State<RecordingScreen> createState() => _RecordingScreenState();
}

class _RecordingScreenState extends State<RecordingScreen>
    with TickerProviderStateMixin {
  final AudioRecorder _audioRecorder = AudioRecorder();
  bool _isRecording = false;
  bool _isProcessing = false;
  bool _hasRecording = false;
  int _seconds = 0;
  Timer? _timer;
  String? _recordingPath;
  Uint8List? _audioBytes;
  String? _errorMessage;
  late AnimationController _pulseController;
  late Animation<double> _pulseAnimation;

  @override
  void initState() {
    super.initState();
    _pulseController = AnimationController(
      duration: const Duration(milliseconds: 1000),
      vsync: this,
    );
    _pulseAnimation = Tween<double>(begin: 1.0, end: 1.2).animate(
      CurvedAnimation(parent: _pulseController, curve: Curves.easeInOut),
    );

    // If skipping recording (symptoms-only), go directly to results
    if (widget.skipRecording && widget.symptomResult != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        Navigator.pushReplacement(
          context,
          MaterialPageRoute(
            builder: (_) => ResultsScreen(assessmentResult: widget.symptomResult!),
          ),
        );
      });
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    _pulseController.dispose();
    _audioRecorder.dispose();
    super.dispose();
  }

  Future<void> _startRecording() async {
    try {
      if (await _audioRecorder.hasPermission()) {
        await _audioRecorder.start(
          const RecordConfig(
            encoder: AudioEncoder.wav,
            sampleRate: 22050,
            numChannels: 1,
          ),
          path: '', // Empty path = platform default temp location / blob on web
        );

        setState(() {
          _isRecording = true;
          _seconds = 0;
          _hasRecording = false;
          _errorMessage = null;
          _audioBytes = null;
        });

        _pulseController.repeat(reverse: true);
        _timer = Timer.periodic(const Duration(seconds: 1), (timer) {
          setState(() => _seconds++);
          if (_seconds >= 15) {
            _stopRecording();
          }
        });
      } else {
        setState(() {
          _errorMessage = 'Microphone permission denied. Please allow access.';
        });
      }
    } catch (e) {
      setState(() {
        _errorMessage = 'Could not start recording: ${e.toString()}';
      });
    }
  }

  Future<void> _stopRecording() async {
    _timer?.cancel();
    _pulseController.stop();

    try {
      final path = await _audioRecorder.stop();
      if (path != null) {
        _recordingPath = path;
        // Fetch bytes from the path (works for both file paths and web blob URLs)
        try {
          final response = await http.get(Uri.parse(path));
          if (response.statusCode == 200) {
            _audioBytes = response.bodyBytes;
          }
        } catch (_) {
          // If http fetch fails (e.g. file:// on mobile), try reading as file
          try {
            final file = await _readFileBytes(path);
            _audioBytes = file;
          } catch (_) {}
        }
      }

      setState(() {
        _isRecording = false;
        _hasRecording = true;
      });
    } catch (e) {
      setState(() {
        _isRecording = false;
        _errorMessage = 'Recording failed: ${e.toString()}';
      });
    }
  }

  Future<Uint8List?> _readFileBytes(String path) async {
    // This will work on mobile/desktop but may fail on web
    try {
      final uri = Uri.file(path);
      final response = await http.get(uri);
      return response.bodyBytes;
    } catch (_) {
      return null;
    }
  }

  Future<void> _submitRecording() async {
    setState(() {
      _isProcessing = true;
      _errorMessage = null;
    });

    try {
      Map<String, dynamic> result;

      if (widget.symptomsData != null) {
        // Combined assessment: symptoms + sound
        result = await ApiService.combinedAssessment(
          symptoms: widget.symptomsData!,
          audioBytes: _audioBytes,
          audioFilename: 'breathing_recording.wav',
        );
      } else if (_audioBytes != null) {
        // Sound-only assessment
        result = await ApiService.analyzeSound(
          _audioBytes!,
          'breathing_recording.wav',
        );
      } else {
        // Symptoms-only (fallback)
        if (widget.symptomsData != null) {
          result = await ApiService.predictSymptoms(widget.symptomsData!);
        } else {
          throw Exception('No data to submit');
        }
      }

      if (!mounted) return;
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => ResultsScreen(assessmentResult: result),
        ),
      );
    } catch (e) {
      setState(() {
        _isProcessing = false;
        _errorMessage =
            'Analysis failed: ${e.toString().replaceAll('Exception: ', '')}';
      });
    }
  }

  void _submitWithoutAudio() async {
    if (widget.symptomsData == null) return;

    setState(() {
      _isProcessing = true;
      _errorMessage = null;
    });

    try {
      final result =
          await ApiService.predictSymptoms(widget.symptomsData!);
      if (!mounted) return;
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => ResultsScreen(assessmentResult: result),
        ),
      );
    } catch (e) {
      setState(() {
        _isProcessing = false;
        _errorMessage = 'Failed: ${e.toString().replaceAll('Exception: ', '')}';
      });
    }
  }

  String _formatTime(int seconds) {
    int mins = seconds ~/ 60;
    int secs = seconds % 60;
    return '${mins.toString().padLeft(2, '0')}:${secs.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    if (widget.skipRecording) {
      return const Scaffold(
        backgroundColor: Color(0xFF1A5276),
        body: Center(child: CircularProgressIndicator(color: Colors.white)),
      );
    }

    if (_isProcessing) {
      return Scaffold(
        backgroundColor: const Color(0xFF1A5276),
        body: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const CircularProgressIndicator(
                  color: Colors.white, strokeWidth: 3),
              const SizedBox(height: 30),
              const Text('Analyzing your breathing...',
                  style: TextStyle(
                      color: Colors.white,
                      fontSize: 20,
                      fontWeight: FontWeight.bold)),
              const SizedBox(height: 10),
              Text('AI model is processing your data',
                  style: TextStyle(
                      color: Colors.white.withOpacity(0.7), fontSize: 16)),
              if (widget.symptomsData != null) ...[
                const SizedBox(height: 8),
                Text('Running combined assessment...',
                    style: TextStyle(
                        color: Colors.white.withOpacity(0.5), fontSize: 13)),
              ],
            ],
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('Breathing Test',
            style: TextStyle(color: Colors.white)),
        backgroundColor: const Color(0xFF1A5276),
        iconTheme: const IconThemeData(color: Colors.white),
      ),
      body: Container(
        width: double.infinity,
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0xFF1A5276), Color(0xFF2874A6)],
          ),
        ),
        child: SafeArea(
          child: Column(
            children: [
              const SizedBox(height: 30),

              // Instructions
              Container(
                margin: const EdgeInsets.symmetric(horizontal: 30),
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  color: Colors.white.withOpacity(0.15),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Column(
                  children: [
                    const Icon(Icons.tips_and_updates,
                        color: Colors.white, size: 30),
                    const SizedBox(height: 12),
                    const Text('Instructions',
                        style: TextStyle(
                            color: Colors.white,
                            fontSize: 18,
                            fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    Text(
                      _isRecording
                          ? 'Breathe normally. Recording stops at 15 seconds.'
                          : _hasRecording
                              ? 'Recording complete! Tap Analyze to submit.'
                              : 'Hold phone near your chest. Tap the mic to start.',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                          color: Colors.white.withOpacity(0.9), fontSize: 14),
                    ),
                  ],
                ),
              ),

              if (_errorMessage != null)
                Padding(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 30, vertical: 12),
                  child: Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Colors.red.withOpacity(0.2),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Text(_errorMessage!,
                        style: const TextStyle(color: Colors.white),
                        textAlign: TextAlign.center),
                  ),
                ),

              const Spacer(),

              // Timer
              Text(_formatTime(_seconds),
                  style: const TextStyle(
                      color: Colors.white,
                      fontSize: 60,
                      fontWeight: FontWeight.w200)),
              Text(
                  _isRecording
                      ? 'Recording...'
                      : _hasRecording
                          ? 'Recording saved'
                          : 'Tap to start',
                  style: TextStyle(
                      color: Colors.white.withOpacity(0.7), fontSize: 16)),

              const SizedBox(height: 40),

              // Record Button
              GestureDetector(
                onTap: _hasRecording
                    ? null
                    : () {
                        if (_isRecording) {
                          _stopRecording();
                        } else {
                          _startRecording();
                        }
                      },
                child: ScaleTransition(
                  scale: _isRecording
                      ? _pulseAnimation
                      : const AlwaysStoppedAnimation(1.0),
                  child: Container(
                    width: 140,
                    height: 140,
                    decoration: BoxDecoration(
                      color: _isRecording
                          ? Colors.red
                          : _hasRecording
                              ? Colors.green
                              : Colors.white,
                      shape: BoxShape.circle,
                      boxShadow: [
                        BoxShadow(
                          color: (_isRecording
                                  ? Colors.red
                                  : _hasRecording
                                      ? Colors.green
                                      : Colors.white)
                              .withOpacity(0.3),
                          blurRadius: 30,
                          spreadRadius: 10,
                        ),
                      ],
                    ),
                    child: Icon(
                      _isRecording
                          ? Icons.stop
                          : _hasRecording
                              ? Icons.check
                              : Icons.mic,
                      size: 60,
                      color: _isRecording || _hasRecording
                          ? Colors.white
                          : const Color(0xFF1A5276),
                    ),
                  ),
                ),
              ),

              const Spacer(),

              // Progress bar (when recording)
              if (_isRecording)
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 50),
                  child: Column(
                    children: [
                      LinearProgressIndicator(
                        value: _seconds / 15,
                        backgroundColor: Colors.white.withOpacity(0.2),
                        valueColor:
                            const AlwaysStoppedAnimation<Color>(Colors.white),
                        minHeight: 6,
                        borderRadius: BorderRadius.circular(3),
                      ),
                      const SizedBox(height: 10),
                      Text('$_seconds/15 seconds',
                          style: TextStyle(
                              color: Colors.white.withOpacity(0.7))),
                    ],
                  ),
                ),

              // Action buttons after recording
              if (_hasRecording && !_isRecording)
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 30),
                  child: Column(
                    children: [
                      SizedBox(
                        width: double.infinity,
                        height: 56,
                        child: ElevatedButton.icon(
                          onPressed: _submitRecording,
                          icon: const Icon(Icons.analytics),
                          label: Text(
                            widget.symptomsData != null
                                ? 'Analyze Combined Assessment'
                                : 'Analyze Breathing',
                            style: const TextStyle(
                                fontSize: 16, fontWeight: FontWeight.bold),
                          ),
                          style: ElevatedButton.styleFrom(
                            backgroundColor: Colors.white,
                            foregroundColor: const Color(0xFF1A5276),
                            shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(16)),
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextButton(
                        onPressed: () {
                          setState(() {
                            _hasRecording = false;
                            _audioBytes = null;
                            _seconds = 0;
                          });
                        },
                        child: const Text('Re-record',
                            style: TextStyle(color: Colors.white70)),
                      ),
                    ],
                  ),
                ),

              // Skip option
              if (!_isRecording &&
                  !_hasRecording &&
                  widget.symptomsData != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: TextButton(
                    onPressed: _submitWithoutAudio,
                    child: const Text(
                      'Skip Recording - Symptoms Only',
                      style: TextStyle(color: Colors.white54),
                    ),
                  ),
                ),

              const SizedBox(height: 40),
            ],
          ),
        ),
      ),
    );
  }
}