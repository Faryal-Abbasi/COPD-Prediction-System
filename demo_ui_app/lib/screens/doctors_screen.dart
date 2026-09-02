import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:geolocator/geolocator.dart';
import '../services/api_service.dart';
import 'dart:async';

class DoctorsScreen extends StatefulWidget {
  const DoctorsScreen({super.key});

  @override
  State<DoctorsScreen> createState() => _DoctorsScreenState();
}

class _DoctorsScreenState extends State<DoctorsScreen> {
  List<Map<String, dynamic>> _doctors = [];
  bool _isLoading = true;
  String? _errorMessage;
  String _locationText = 'Detecting location...';
  double? _lat;
  double? _lng;
  final _searchController = TextEditingController();
  String _keyword = 'pulmonologist lung doctor COPD';

  @override
  void initState() {
    super.initState();
    _fetchLocation();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _fetchLocation() async {
    // Try actual geolocation first
    final pos = await _getPosition();
    if (pos != null) {
      _lat = pos['lat'];
      _lng = pos['lng'];
      setState(() => _locationText = 'Current Location');
      await _fetchWithCoords(_lat!, _lng!);
    } else {
      // Fallback to Abbottabad
      setState(() => _locationText = 'Abbottabad, Pakistan (default)');
      await _fetchWithCoords(34.1463, 73.2117);
    }
  }

  Future<Map<String, double>?> _getPosition() async {
    try {
      // Check if location services are enabled
      bool serviceEnabled = await Geolocator.isLocationServiceEnabled();
      if (!serviceEnabled) {
        return null;
      }

      // Check for permissions
      LocationPermission permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
        if (permission == LocationPermission.denied) {
          return null;
        }
      }

      if (permission == LocationPermission.deniedForever) {
        return null;
      }

      // Get current location
      final Position position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.low,
          timeLimit: Duration(seconds: 10),
        ),
      );

      return {
        'lat': position.latitude,
        'lng': position.longitude,
      };
    } catch (_) {
      return null;
    }
  }

  Future<void> _fetchWithCoords(double lat, double lng) async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    _lat = lat;
    _lng = lng;

    try {
      final result = await ApiService.getNearbyDoctors(
        lat,
        lng,
        keyword: _keyword,
      );

      final List<dynamic> results = result['doctors'] ?? [];
      setState(() {
        _doctors = results.map<Map<String, dynamic>>((d) {
          return {
            'name': d['name'] ?? 'Unknown',
            'address': d['address'] ?? d['vicinity'] ?? '',
            'rating': (d['rating'] as num?)?.toDouble() ?? 0.0,
            'total_ratings': d['total_ratings'] ?? d['user_ratings_total'] ?? 0,
            'place_id': d['place_id'] ?? '',
            'open_now': d['is_open'] ?? d['opening_hours']?['open_now'] ?? false,
            'types': List<String>.from(d['types'] ?? []),
            'location': d['location'] ?? d['geometry']?['location'],
          };
        }).toList();
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _isLoading = false;
        _errorMessage =
            'Failed to find doctors: ${e.toString().replaceAll('Exception: ', '')}';
      });
    }
  }

  void _searchDoctors() {
    final query = _searchController.text.trim();
    if (query.isNotEmpty) {
      _keyword = query;
    } else {
      _keyword = 'pulmonologist lung doctor COPD';
    }
    if (_lat != null && _lng != null) {
      _fetchWithCoords(_lat!, _lng!);
    }
  }

  Future<void> _openInMaps(Map<String, dynamic> doctor) async {
    final loc = doctor['location'];
    if (loc != null) {
      final url =
          'https://www.google.com/maps/search/?api=1&query=${loc['lat']},${loc['lng']}&query_place_id=${doctor['place_id']}';
      final uri = Uri.parse(url);
      if (await canLaunchUrl(uri)) {
        await launchUrl(uri, mode: LaunchMode.externalApplication);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF5F7FA),
      appBar: AppBar(
        backgroundColor: const Color(0xFF1A5276),
        title:
            const Text('Find Doctors', style: TextStyle(color: Colors.white)),
        iconTheme: const IconThemeData(color: Colors.white),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: () {
              if (_lat != null && _lng != null) {
                _fetchWithCoords(_lat!, _lng!);
              }
            },
          ),
        ],
      ),
      body: Column(
        children: [
          _buildSearchHeader(),
          Expanded(child: _buildBody()),
        ],
      ),
    );
  }

  Widget _buildSearchHeader() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: const BoxDecoration(
        color: Color(0xFF1A5276),
        borderRadius: BorderRadius.only(
          bottomLeft: Radius.circular(30),
          bottomRight: Radius.circular(30),
        ),
      ),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 20),
            decoration: BoxDecoration(
                color: Colors.white, borderRadius: BorderRadius.circular(15)),
            child: TextField(
              controller: _searchController,
              onSubmitted: (_) => _searchDoctors(),
              decoration: InputDecoration(
                hintText: 'Search doctors, hospitals...',
                icon: const Icon(Icons.search, color: Color(0xFF1A5276)),
                border: InputBorder.none,
                suffixIcon: IconButton(
                  icon: const Icon(Icons.send, size: 20),
                  onPressed: _searchDoctors,
                ),
              ),
            ),
          ),
          const SizedBox(height: 15),
          Row(
            children: [
              const Icon(Icons.location_on, color: Colors.white70, size: 18),
              const SizedBox(width: 5),
              Expanded(
                child: Text(_locationText,
                    style: const TextStyle(color: Colors.white70)),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            CircularProgressIndicator(color: Color(0xFF1A5276)),
            SizedBox(height: 16),
            Text('Finding nearby doctors...',
                style: TextStyle(color: Colors.grey)),
          ],
        ),
      );
    }

    if (_errorMessage != null && _doctors.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(30),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.error_outline, size: 60, color: Colors.red),
              const SizedBox(height: 16),
              Text(_errorMessage!,
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 16)),
              const SizedBox(height: 20),
              ElevatedButton(
                onPressed: () {
                  if (_lat != null && _lng != null) {
                    _fetchWithCoords(_lat!, _lng!);
                  }
                },
                child: const Text('Retry'),
              ),
            ],
          ),
        ),
      );
    }

    if (_doctors.isEmpty) {
      return const Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.search_off, size: 60, color: Colors.grey),
            SizedBox(height: 16),
            Text('No doctors found nearby',
                style: TextStyle(fontSize: 16, color: Colors.grey)),
            SizedBox(height: 8),
            Text('Try a different search term',
                style: TextStyle(color: Colors.grey)),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: () => _fetchWithCoords(_lat!, _lng!),
      child: ListView.builder(
        padding: const EdgeInsets.all(20),
        itemCount: _doctors.length,
        itemBuilder: (context, index) => _buildDoctorCard(_doctors[index]),
      ),
    );
  }

  Widget _buildDoctorCard(Map<String, dynamic> doctor) {
    final name = doctor['name'] as String;
    final initial = name.isNotEmpty ? name[0] : '?';
    final rating = doctor['rating'] as double;
    final totalRatings = doctor['total_ratings'] as int;
    final isOpen = doctor['open_now'] as bool;
    final address = doctor['address'] as String;

    return Container(
      margin: const EdgeInsets.only(bottom: 15),
      padding: const EdgeInsets.all(15),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(color: Colors.grey.withOpacity(0.1), blurRadius: 15)
        ],
      ),
      child: Column(
        children: [
          Row(
            children: [
              Container(
                width: 60,
                height: 60,
                decoration: const BoxDecoration(
                  gradient: LinearGradient(
                      colors: [Color(0xFF1A5276), Color(0xFF2874A6)]),
                  shape: BoxShape.circle,
                ),
                child: Center(
                  child: Text(initial,
                      style: const TextStyle(
                          color: Colors.white,
                          fontSize: 24,
                          fontWeight: FontWeight.bold)),
                ),
              ),
              const SizedBox(width: 15),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: Text(name,
                              style: const TextStyle(
                                  fontSize: 16, fontWeight: FontWeight.bold)),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(
                              horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: isOpen
                                ? Colors.green.shade50
                                : Colors.red.shade50,
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Text(
                            isOpen ? 'Open' : 'Closed',
                            style: TextStyle(
                                color: isOpen ? Colors.green : Colors.red,
                                fontSize: 11,
                                fontWeight: FontWeight.w500),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 5),
                    Row(
                      children: [
                        Icon(Icons.location_on,
                            size: 14, color: Colors.grey.shade400),
                        const SizedBox(width: 4),
                        Expanded(
                          child: Text(address,
                              style: TextStyle(
                                  color: Colors.grey.shade500, fontSize: 12),
                              overflow: TextOverflow.ellipsis,
                              maxLines: 2),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 15),
          const Divider(height: 1),
          const SizedBox(height: 15),
          Row(
            children: [
              _infoChip(Icons.star, rating > 0 ? '$rating' : 'N/A',
                  Colors.orange),
              _infoChip(Icons.reviews, '$totalRatings reviews', Colors.blue),
            ],
          ),
          const SizedBox(height: 15),
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => _openInMaps(doctor),
                  icon: const Icon(Icons.map, size: 18),
                  label: const Text('Map'),
                  style: OutlinedButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    side: const BorderSide(color: Color(0xFF1A5276)),
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12)),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: ElevatedButton.icon(
                  onPressed: () => _viewDetails(doctor['place_id']),
                  icon: const Icon(Icons.info_outline, size: 18),
                  label: const Text('Details'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF1A5276),
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 12),
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12)),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  void _viewDetails(String placeId) async {
    if (placeId.isEmpty) return;

    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (_) => const Center(child: CircularProgressIndicator()),
    );

    try {
      final details = await ApiService.getDoctorDetails(placeId);
      if (!mounted) return;
      Navigator.pop(context); // dismiss loading

      final result = details['result'] ?? details;
      showModalBottomSheet(
        context: context,
        isScrollControlled: true,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(25)),
        ),
        builder: (_) => _buildDetailsSheet(result),
      );
    } catch (e) {
      if (!mounted) return;
      Navigator.pop(context); // dismiss loading
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
            content: Text('Failed to load details: ${e.toString()}'),
            backgroundColor: Colors.red),
      );
    }
  }

  Widget _buildDetailsSheet(Map<String, dynamic> detail) {
    final name = detail['name'] ?? 'Unknown';
    final address = detail['formatted_address'] ?? detail['vicinity'] ?? '';
    final phone = detail['formatted_phone_number'] ?? '';
    final website = detail['website'] ?? '';
    final rating = (detail['rating'] as num?)?.toDouble() ?? 0.0;
    final List<dynamic> reviews = detail['reviews'] ?? [];

    return DraggableScrollableSheet(
      initialChildSize: 0.7,
      maxChildSize: 0.95,
      minChildSize: 0.4,
      expand: false,
      builder: (_, controller) {
        return SingleChildScrollView(
          controller: controller,
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  decoration: BoxDecoration(
                      color: Colors.grey.shade300,
                      borderRadius: BorderRadius.circular(2)),
                ),
              ),
              const SizedBox(height: 20),
              Text(name,
                  style: const TextStyle(
                      fontSize: 22, fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
              if (address.isNotEmpty)
                Row(
                  children: [
                    const Icon(Icons.location_on,
                        size: 16, color: Colors.grey),
                    const SizedBox(width: 6),
                    Expanded(
                        child: Text(address,
                            style: const TextStyle(color: Colors.grey))),
                  ],
                ),
              if (phone.isNotEmpty) ...[
                const SizedBox(height: 8),
                GestureDetector(
                  onTap: () => launchUrl(Uri.parse('tel:$phone')),
                  child: Row(
                    children: [
                      const Icon(Icons.phone,
                          size: 16, color: Color(0xFF1A5276)),
                      const SizedBox(width: 6),
                      Text(phone,
                          style: const TextStyle(
                              color: Color(0xFF1A5276),
                              fontWeight: FontWeight.w500)),
                    ],
                  ),
                ),
              ],
              if (website.isNotEmpty) ...[
                const SizedBox(height: 8),
                GestureDetector(
                  onTap: () => launchUrl(Uri.parse(website),
                      mode: LaunchMode.externalApplication),
                  child: const Row(
                    children: [
                      Icon(Icons.language, size: 16, color: Color(0xFF1A5276)),
                      SizedBox(width: 6),
                      Text('Visit Website',
                          style: TextStyle(
                              color: Color(0xFF1A5276),
                              decoration: TextDecoration.underline)),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 16),
              if (rating > 0)
                Row(
                  children: [
                    ...List.generate(
                        5,
                        (i) => Icon(
                              i < rating.round()
                                  ? Icons.star
                                  : Icons.star_border,
                              color: Colors.orange,
                              size: 20,
                            )),
                    const SizedBox(width: 8),
                    Text('$rating',
                        style: const TextStyle(fontWeight: FontWeight.bold)),
                  ],
                ),
              if (reviews.isNotEmpty) ...[
                const SizedBox(height: 20),
                const Text('Reviews',
                    style:
                        TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                const SizedBox(height: 12),
                ...reviews.take(5).map((r) => Container(
                      margin: const EdgeInsets.only(bottom: 12),
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: Colors.grey.shade50,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Text(r['author_name'] ?? '',
                                  style: const TextStyle(
                                      fontWeight: FontWeight.bold)),
                              const Spacer(),
                              ...List.generate(
                                  (r['rating'] as num?)?.toInt() ?? 0,
                                  (_) => const Icon(Icons.star,
                                      color: Colors.orange, size: 14)),
                            ],
                          ),
                          const SizedBox(height: 6),
                          Text(r['text'] ?? '',
                              maxLines: 4,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                  fontSize: 13, color: Colors.grey.shade700)),
                        ],
                      ),
                    )),
              ],
              const SizedBox(height: 20),
            ],
          ),
        );
      },
    );
  }

  Widget _infoChip(IconData icon, String text, Color color) {
    return Expanded(
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(icon, size: 16, color: color),
          const SizedBox(width: 5),
          Flexible(
            child: Text(text,
                style: TextStyle(color: Colors.grey.shade700, fontSize: 12),
                overflow: TextOverflow.ellipsis),
          ),
        ],
      ),
    );
  }
}
