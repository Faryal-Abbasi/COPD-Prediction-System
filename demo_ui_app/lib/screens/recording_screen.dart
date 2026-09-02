import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'dart:async';
import 'dart:typed_data';
import 'package:record/record.dart';
import 'results_screen.dart';
import '../services/api_service.dart';
import '../services/recording_platform.dart';
import '../services/audio_file_picker.dart';
import '../widgets/audio_upload_info.dart';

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
  bool _showRecordingMode = true;
  int _seconds = 0;
  Timer? _timer;
  String? _recordingPath;
  Uint8List? _audioBytes;
  String? _audioFilename;
  String _audioSource = 'recorded';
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
      print('DEBUG: Checking permissions...');
      final hasPermission = await _audioRecorder.hasPermission();
      if (!hasPermission) {
        setState(() {
          _errorMessage = 'Microphone permission denied. Please allow access in settings.';
        });
        return;
      }

      final tempPath = kIsWeb ? '' : await createRecordingPath();
      print('DEBUG: Starting recording at $tempPath...');
      
      await _audioRecorder.start(
        const RecordConfig(
          encoder: AudioEncoder.wav,
          sampleRate: 22050,
          numChannels: 1,
          bitRate: 128000,
        ),
        path: tempPath,
      );

      setState(() {
        _isRecording = true;
        _seconds = 0;
        _hasRecording = false;
        _errorMessage = null;
        _audioBytes = null;
        _recordingPath = null;
      });

      _pulseController.repeat(reverse: true);
      _timer = Timer.periodic(const Duration(seconds: 1), (timer) {
        setState(() => _seconds++);
        if (_seconds >= 15) {
          _stopRecording();
        }
      });
    } catch (e) {
      print('DEBUG: Start recording error: $e');
      setState(() {
        _errorMessage = 'Could not start recording: ${e.toString()}';
      });
    }
  }

  Future<void> _stopRecording() async {
    _timer?.cancel();
    _pulseController.stop();
    print('DEBUG: Stopping recording...');

    try {
      final stopResult = await _audioRecorder.stop();
      print('DEBUG: Recording stopped, path from stop(): $stopResult');
      
      String? pathToRead = stopResult;
      pathToRead ??= _recordingPath;

      if (pathToRead == null || pathToRead.isEmpty) {
        setState(() {
          _errorMessage = 'Could not get recording path. Please try again.';
        });
        return;
      }

      _recordingPath = pathToRead;
      try {
        final bytes = await readRecordedAudioBytes(pathToRead);
        if (bytes == null || bytes.isEmpty) {
          setState(() {
            _errorMessage = 'Recording could not be read. Please try again.';
            _hasRecording = false;
          });
          return;
        }

        if (bytes.length < 1000) {
          setState(() {
            _errorMessage = 'Recording too short. Please record a longer sample.';
            _hasRecording = false;
          });
          return;
        }

        _audioBytes = bytes;
        print('DEBUG: Read ${_audioBytes?.length} bytes successfully');
        setState(() {
          _hasRecording = true;
        });
      } catch (e) {
        print('DEBUG: Recording read error: $e');
        setState(() {
          _errorMessage = 'Failed to read recording: ${e.toString()}';
        });
      }

      setState(() {
        _isRecording = false;
      });
    } catch (e) {
      print('DEBUG: Stop recording error: $e');
      setState(() {
        _isRecording = false;
        _errorMessage = 'Recording failed: ${e.toString()}';
      });
    }
  }

  Future<void> _pickAudioFile() async {
    try {
      setState(() {
        _errorMessage = null;
      });

      final result = await AudioFilePicker.pickAudioFile();
      
      if (result == null) {
        return;
      }

      setState(() {
        _audioBytes = result.bytes;
        _audioFilename = result.filename;
        _audioSource = 'uploaded';
        _hasRecording = true;
        _errorMessage = null;
      });

      print('DEBUG: Audio file selected: ${result.filename} (${result.bytes.length} bytes, format: ${result.format})');
    } on UnsupportedFormatError catch (e) {
      print('DEBUG: Unsupported format error: $e');
      setState(() {
        _errorMessage = e.message;
        _hasRecording = false;
        _audioBytes = null;
      });
    } on FileTooLargeError catch (e) {
      print('DEBUG: File too large error: $e');
      setState(() {
        _errorMessage = e.message;
        _hasRecording = false;
        _audioBytes = null;
      });
    } on FileTooSmallError catch (e) {
      print('DEBUG: File too small error: $e');
      setState(() {
        _errorMessage = e.message;
        _hasRecording = false;
        _audioBytes = null;
      });
    } on AudioValidationError catch (e) {
      print('DEBUG: Audio validation error: $e');
      setState(() {
        _errorMessage = e.message;
        _hasRecording = false;
        _audioBytes = null;
      });
    } catch (e) {
      print('DEBUG: Audio file picker error: $e');
      setState(() {
        _errorMessage = 'Unable to select audio file.\nPlease try again.';
        _hasRecording = false;
        _audioBytes = null;
      });
    }
  }

  void _resetAudio() {
    setState(() {
      _audioBytes = null;
      _audioFilename = null;
      _audioSource = 'recorded';
      _hasRecording = false;
      _seconds = 0;
      _errorMessage = null;
      _recordingPath = null;
      _showRecordingMode = true;
    });
  }

  Future<void> _submitRecording() async {
    if (_audioBytes == null) {
      setState(() {
        _errorMessage = 'No audio recorded. Please record first.';
      });
      return;
    }

    setState(() {
      _isProcessing = true;
      _errorMessage = null;
    });

    try {
      print('DEBUG: Submitting recording...');
      Map<String, dynamic> result;

      if (widget.symptomsData != null) {
        print('DEBUG: Running combined assessment');
        result = await ApiService.combinedAssessment(
          symptoms: widget.symptomsData!,
          audioBytes: _audioBytes,
          audioFilename: 'breathing_recording.wav',
          audioSource: _audioSource,
        );
      } else if (_audioBytes != null) {
        print('DEBUG: Running sound-only assessment');
        result = await ApiService.analyzeSound(
          _audioBytes!,
          'breathing_recording.wav',
        );
      } else {
        if (widget.symptomsData != null) {
          result = await ApiService.predictSymptoms(widget.symptomsData!);
        } else {
          throw Exception('No data to submit');
        }
      }

      print('DEBUG: Got result, navigating to results');
      if (!mounted) return;
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => ResultsScreen(assessmentResult: result),
        ),
      );
    } catch (e) {
      print('DEBUG: Submit error: $e');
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
        height: double.infinity,
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0xFF1A5276), Color(0xFF2874A6)],
          ),
        ),
        child: SafeArea(
          child: SingleChildScrollView(
            child: Column(
              children: [
                const SizedBox(height: 12),

                // Instructions
                Container(
                  margin: const EdgeInsets.symmetric(horizontal: 20),
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: Colors.white.withOpacity(0.15),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Column(
                    children: [
                      const Icon(Icons.tips_and_updates,
                          color: Colors.white, size: 26),
                      const SizedBox(height: 8),
                      const Text('Instructions',
                          style: TextStyle(
                              color: Colors.white,
                              fontSize: 14,
                              fontWeight: FontWeight.bold)),
                      const SizedBox(height: 5),
                      Text(
                        _isRecording
                            ? 'Breathe normally. Recording stops at 15 seconds.'
                            : _hasRecording
                                ? 'Recording complete! Tap Analyze to submit.'
                                : 'Hold phone near your chest. Tap the mic to start.',
                        textAlign: TextAlign.center,
                        style: TextStyle(
                            color: Colors.white.withOpacity(0.9), fontSize: 12),
                      ),
                    ],
                  ),
                ),

                if (_errorMessage != null)
                  Padding(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: AudioUploadError(
                      errorMessage: _errorMessage!,
                      onDismiss: () {
                        setState(() {
                          _errorMessage = null;
                        });
                      },
                    ),
                  ),

                const SizedBox(height: 12),

                // INITIAL STATE: Show upload info and buttons
                if (!_hasRecording && !_isRecording && _showRecordingMode)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 14),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        AudioUploadInfo(
                          padding: const EdgeInsets.all(11),
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              child: ElevatedButton.icon(
                                onPressed: _startRecording,
                                icon: const Icon(Icons.mic, size: 16),
                                label: const Text('Record'),
                                style: ElevatedButton.styleFrom(
                                  backgroundColor: Colors.white,
                                  foregroundColor: const Color(0xFF1A5276),
                                  padding: const EdgeInsets.symmetric(vertical: 10),
                                ),
                              ),
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: ElevatedButton.icon(
                                onPressed: _pickAudioFile,
                                icon: const Icon(Icons.folder_open, size: 16),
                                label: const Text('Upload'),
                                style: ElevatedButton.styleFrom(
                                  backgroundColor: Colors.white.withOpacity(0.25),
                                  foregroundColor: Colors.white,
                                  side: BorderSide(
                                    color: Colors.white.withOpacity(0.4),
                                  ),
                                  padding: const EdgeInsets.symmetric(vertical: 10),
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                      ],
                    ),
                  ),

                // AFTER FILE SELECTION: Show selected file info
                if (_hasRecording && !_isRecording)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                    child: _audioSource == 'uploaded'
                        ? SelectedAudioFileInfo(
                            filename: _audioFilename!,
                            fileSizeBytes: _audioBytes?.length ?? 0,
                            format: _audioFilename!.split('.').last,
                            onRemove: _resetAudio,
                          )
                        : SelectedAudioFileInfo(
                            filename: 'breathing_recording.wav',
                            fileSizeBytes: _audioBytes?.length ?? 0,
                            format: 'wav',
                            onRemove: _resetAudio,
                          ),
                  ),

                const SizedBox(height: 24),

                // Timer display
                if (_isRecording || (_showRecordingMode && _seconds > 0))
                  Column(
                    children: [
                      Text(_formatTime(_seconds),
                          style: const TextStyle(
                              color: Colors.white,
                              fontSize: 42,
                              fontWeight: FontWeight.w200)),
                      Text(
                          _isRecording
                              ? 'Recording...'
                              : _hasRecording
                                  ? 'Audio saved'
                                  : 'Tap to start',
                          style: TextStyle(
                              color: Colors.white.withOpacity(0.7), fontSize: 12)),
                      const SizedBox(height: 16),
                    ],
                  ),

                // Record Button
                if (_showRecordingMode && !_hasRecording)
                  GestureDetector(
                    onTap: _isRecording ? _stopRecording : _startRecording,
                    child: ScaleTransition(
                      scale: _isRecording
                          ? _pulseAnimation
                          : const AlwaysStoppedAnimation(1.0),
                      child: Container(
                        width: 88,
                        height: 88,
                        decoration: BoxDecoration(
                          color: _isRecording ? Colors.red : Colors.white,
                          shape: BoxShape.circle,
                          boxShadow: [
                            BoxShadow(
                              color: (_isRecording ? Colors.red : Colors.white)
                                  .withOpacity(0.25),
                              blurRadius: 12,
                              spreadRadius: 2,
                            ),
                          ],
                        ),
                        child: Icon(
                          _isRecording ? Icons.stop : Icons.mic,
                          size: 34,
                          color: _isRecording
                              ? Colors.white
                              : const Color(0xFF1A5276),
                        ),
                      ),
                    ),
                  ),

                // Progress bar during recording
                if (_isRecording)
                  Padding(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 40, vertical: 12),
                    child: Column(
                      children: [
                        LinearProgressIndicator(
                          value: _seconds / 15,
                          backgroundColor: Colors.white.withOpacity(0.2),
                          valueColor:
                              const AlwaysStoppedAnimation<Color>(Colors.white),
                          minHeight: 3,
                          borderRadius: BorderRadius.circular(2),
                        ),
                        const SizedBox(height: 4),
                        Text('$_seconds/15 sec',
                            style: TextStyle(
                                color: Colors.white.withOpacity(0.6),
                                fontSize: 10)),
                      ],
                    ),
                  ),

                const SizedBox(height: 24),

                // ACTION BUTTONS (After has recording)
                if (_hasRecording && !_isRecording)
                  Padding(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 28, vertical: 8),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        SizedBox(
                          width: double.infinity,
                          height: 44,
                          child: ElevatedButton.icon(
                            onPressed: _submitRecording,
                            icon: const Icon(Icons.analytics, size: 15),
                            label: const Text(
                              'Analyze',
                              style: TextStyle(
                                  fontWeight: FontWeight.bold, fontSize: 13),
                            ),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: Colors.white,
                              foregroundColor: const Color(0xFF1A5276),
                              shape: RoundedRectangleBorder(
                                  borderRadius: BorderRadius.circular(10)),
                            ),
                          ),
                        ),
                        const SizedBox(height: 4),
                        TextButton(
                          onPressed: _resetAudio,
                          child: Text(
                            _audioSource == 'uploaded'
                                ? 'Choose Different File'
                                : 'Re-record',
                            style: const TextStyle(
                                color: Colors.white70, fontSize: 10),
                          ),
                        ),
                      ],
                    ),
                  ),

                // SKIP OPTION
                if (!_isRecording &&
                    !_hasRecording &&
                    widget.symptomsData != null &&
                    _showRecordingMode)
                  TextButton(
                    onPressed: _submitWithoutAudio,
                    child: const Text(
                      'Skip Audio - Symptoms Only',
                      style: TextStyle(color: Colors.white54, fontSize: 10),
                    ),
                  ),

                const SizedBox(height: 24),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
