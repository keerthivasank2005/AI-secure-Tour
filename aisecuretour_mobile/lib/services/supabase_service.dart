import 'package:supabase_flutter/supabase_flutter.dart';
import 'package:geolocator/geolocator.dart';

class SupabaseService {
  final SupabaseClient _client = Supabase.instance.client;

  Future<bool> triggerSOS(Position position, int batteryLevel) async {
    try {
      final response = await _client.from('emergencies').insert({
        // Since we don't have auth fully setup in the app, we'll send it as a dummy user ID 
        // or let RLS handle it if we authenticate anonymously.
        // For this prototype, we'll rely on the RLS rules we set. If anonymous inserts are failing,
        // you might need to adjust RLS to allow anon inserts for emergencies.
        'emergency_type': 'Panic Button (Mobile App)',
        // PostGIS point format: Point(lng lat)
        'location': 'POINT(${position.longitude} ${position.latitude})',
        'battery_level': batteryLevel,
        'trust_score': 0.95,
        'status': 'NEW',
        'device_fingerprint': 'Flutter-Mobile-Device',
      });
      return true;
    } catch (e) {
      print('Error triggering SOS: $e');
      return false;
    }
  }
}
