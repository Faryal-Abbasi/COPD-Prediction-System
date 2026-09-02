import 'package:flutter/material.dart';
import '../services/audio_file_picker.dart';

/// Widget to display audio upload requirements and information to user
/// Shows supported formats, max file size, recommended duration, and preferred format
class AudioUploadInfo extends StatelessWidget {
  final double? maxWidth;
  final EdgeInsets? padding;

  const AudioUploadInfo({
    Key? key,
    this.maxWidth,
    this.padding,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: BoxConstraints(
        maxWidth: maxWidth ?? double.infinity,
      ),
      padding: padding ?? const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFFE3F2FD), // Light blue background
        borderRadius: BorderRadius.circular(8),
        border: Border.all(
          color: const Color(0xFF1A5276), // Dark blue border
          width: 1,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          // Title
          Text(
            'Upload Breathing Audio',
            style: Theme.of(context).textTheme.titleMedium?.copyWith(
              color: const Color(0xFF1A5276),
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 12),

          // Supported formats row
          _buildInfoRow(
            context,
            label: 'Supported formats:',
            value: AudioFilePicker.getSupportedFormatsDisplay(),
          ),
          const SizedBox(height: 8),

          // Maximum file size row
          _buildInfoRow(
            context,
            label: 'Maximum file size:',
            value: AudioFilePicker.getMaxFileSizeMB(),
          ),
          const SizedBox(height: 8),

          // Recommended duration row
          _buildInfoRow(
            context,
            label: 'Recommended duration:',
            value: AudioFilePicker.recommendedDuration,
            isRecommendation: true,
          ),
          const SizedBox(height: 8),

          // Preferred format row
          _buildPreferredFormatRow(context),
        ],
      ),
    );
  }

  Widget _buildInfoRow(
    BuildContext context, {
    required String label,
    required String value,
    bool isRecommendation = false,
  }) {
    return RichText(
      text: TextSpan(
        style: TextStyle(
          fontSize: 13,
          color: const Color(0xFF424242),
        ),
        children: [
          TextSpan(
            text: label,
            style: const TextStyle(
              fontWeight: FontWeight.w500,
              color: Color(0xFF1A5276),
            ),
          ),
          TextSpan(
            text: ' $value',
            style: TextStyle(
              fontWeight: FontWeight.w600,
              color: const Color(0xFF1A5276),
            ),
          ),
          if (isRecommendation)
            const TextSpan(
              text: ' (recommended)',
              style: TextStyle(
                fontStyle: FontStyle.italic,
                color: Color(0xFF757575),
                fontWeight: FontWeight.normal,
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildPreferredFormatRow(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: const Color(0xFFFFF9C4), // Light yellow background for preferred
        borderRadius: BorderRadius.circular(4),
        border: Border.all(
          color: const Color(0xFFFBC02D), // Yellow border
          width: 1,
        ),
      ),
      child: RichText(
        text: TextSpan(
          style: const TextStyle(
            fontSize: 13,
            color: Color(0xFF424242),
          ),
          children: [
            const TextSpan(
              text: 'Preferred format: ',
              style: TextStyle(
                fontWeight: FontWeight.w500,
                color: Color(0xFF1A5276),
              ),
            ),
            TextSpan(
              text: 'WAV',
              style: const TextStyle(
                fontWeight: FontWeight.bold,
                color: Color(0xFFF57F17), // Orange/brown for WAV
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Widget to display selected audio file information
/// Shows filename, file size, and format after selection
class SelectedAudioFileInfo extends StatelessWidget {
  final String filename;
  final int fileSizeBytes;
  final String format;
  final VoidCallback onRemove;

  const SelectedAudioFileInfo({
    Key? key,
    required this.filename,
    required this.fileSizeBytes,
    required this.format,
    required this.onRemove,
  }) : super(key: key);

  String _formatFileSize(int bytes) {
    if (bytes < 1024) {
      return '$bytes B';
    } else if (bytes < 1024 * 1024) {
      return '${(bytes / 1024).toStringAsFixed(1)} KB';
    } else {
      return '${(bytes / (1024 * 1024)).toStringAsFixed(1)} MB';
    }
  }

  @override
  Widget build(BuildContext context) {
    final isPreferred = AudioFilePicker.isPreferredFormat(format);
    
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFFE8F5E9), // Light green background for selected
        borderRadius: BorderRadius.circular(8),
        border: Border.all(
          color: const Color(0xFF2E7D32), // Green border for selected
          width: 2,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          // Header
          Row(
            children: [
              const Text(
                '✓',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF2E7D32),
                ),
              ),
              const SizedBox(width: 8),
              Text(
                'Selected Audio',
                style: Theme.of(context).textTheme.titleSmall?.copyWith(
                  color: const Color(0xFF2E7D32),
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),

          // Filename
          Text(
            filename,
            style: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: Color(0xFF1A5276),
            ),
            overflow: TextOverflow.ellipsis,
            maxLines: 2,
          ),
          const SizedBox(height: 8),

          // File details row
          Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Expanded(
                child: Text(
                  'Size: ${_formatFileSize(fileSizeBytes)}',
                  style: const TextStyle(
                    fontSize: 13,
                    color: Color(0xFF424242),
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 4,
                ),
                decoration: BoxDecoration(
                  color: isPreferred
                      ? const Color(0xFFFFF9C4)
                      : const Color(0xFFE0E0E0),
                  borderRadius: BorderRadius.circular(4),
                  border: Border.all(
                    color: isPreferred
                        ? const Color(0xFFFBC02D)
                        : const Color(0xFFBDBDBD),
                    width: 1,
                  ),
                ),
                child: Text(
                  format.toUpperCase(),
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    color: isPreferred
                        ? const Color(0xFFF57F17)
                        : const Color(0xFF424242),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),

          // Remove button
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: onRemove,
              icon: const Icon(Icons.close, size: 16),
              label: const Text('Remove'),
              style: OutlinedButton.styleFrom(
                foregroundColor: const Color(0xFFC62828),
                side: const BorderSide(
                  color: Color(0xFFC62828),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// Widget to display audio upload error messages
/// Shows user-friendly error messages for various scenarios
class AudioUploadError extends StatelessWidget {
  final String errorMessage;
  final VoidCallback? onDismiss;

  const AudioUploadError({
    Key? key,
    required this.errorMessage,
    this.onDismiss,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xFFFFEBEE), // Light red background
        borderRadius: BorderRadius.circular(6),
        border: Border.all(
          color: const Color(0xFFC62828), // Red border
          width: 1,
        ),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            '⚠️',
            style: TextStyle(fontSize: 16),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  errorMessage,
                  style: const TextStyle(
                    fontSize: 13,
                    color: Color(0xFFC62828),
                    fontWeight: FontWeight.w500,
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),
          if (onDismiss != null) ...[
            const SizedBox(width: 8),
            GestureDetector(
              onTap: onDismiss,
              child: const Icon(
                Icons.close,
                size: 16,
                color: Color(0xFFC62828),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
