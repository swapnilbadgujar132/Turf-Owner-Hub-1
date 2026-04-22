import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  ActivityIndicator,
  Image,
  FlatList,
} from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import api from '../utils';
import LocationText from '../../components/LocationText';

export default function CustomerTurfDetails() {
  const router = useRouter();
  const { id } = useLocalSearchParams();
  const [turf, setTurf] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchTurf();
  }, [id]);

  const fetchTurf = async () => {
    try {
      const response = await api.get(`/turfs/${id}`);
      setTurf(response.data);
    } catch (error: any) {
      Alert.alert('Error', 'Failed to fetch turf details');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color="#10b981" />
      </View>
    );
  }

  if (!turf) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorText}>Turf not found</Text>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color="#ffffff" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Turf Details</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent}>
        {turf.images && turf.images.length > 0 ? (
          <FlatList
            data={turf.images}
            horizontal
            pagingEnabled
            showsHorizontalScrollIndicator={false}
            renderItem={({ item }) => (
              <Image source={{ uri: item }} style={styles.image} />
            )}
            keyExtractor={(_, index) => index.toString()}
          />
        ) : (
          <View style={styles.noImage}>
            <Ionicons name="image-outline" size={60} color="#64748b" />
          </View>
        )}

        <View style={styles.content}>
          <Text style={styles.name}>{turf.name}</Text>

          <View style={styles.infoRow}>
            <LocationText location={turf.location} detailed iconColor="#10b981" iconSize={20} style={styles.location} numberOfLines={3} />
          </View>

          <View style={styles.priceCard}>
            <Text style={styles.priceLabel}>Price per Hour</Text>
            <Text style={styles.price}>₹{turf.pricePerHour}</Text>
            {turf.pricingReason && (
              <Text style={styles.pricingReason}>{turf.pricingReason}</Text>
            )}
          </View>

          {turf.description && (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Description</Text>
              <Text style={styles.description}>{turf.description}</Text>
            </View>
          )}

          {turf.amenities && turf.amenities.length > 0 && (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Amenities</Text>
              <View style={styles.amenitiesContainer}>
                {turf.amenities.map((amenity: string, index: number) => (
                  <View key={index} style={styles.amenityTag}>
                    <Ionicons name="checkmark-circle" size={16} color="#10b981" />
                    <Text style={styles.amenityText}>{amenity}</Text>
                  </View>
                ))}
              </View>
            </View>
          )}

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Contact</Text>
            <View style={styles.contactCard}>
              <View style={styles.contactRow}>
                <Ionicons name="person" size={20} color="#10b981" />
                <Text style={styles.contactText}>{turf.ownerName}</Text>
              </View>
              <View style={styles.contactRow}>
                <Ionicons name="call" size={20} color="#10b981" />
                <Text style={styles.contactText}>{turf.ownerPhone}</Text>
              </View>
            </View>
          </View>
        </View>
      </ScrollView>

      <View style={styles.footer}>
        <TouchableOpacity
          style={styles.bookButton}
          onPress={() => router.push(`/customer/book-turf?id=${id}`)}
        >
          <Text style={styles.bookButtonText}>Book Now</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f172a',
  },
  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#0f172a',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 24,
    paddingTop: 56,
    backgroundColor: '#1e293b',
  },
  backButton: {
    padding: 8,
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#ffffff',
  },
  scrollContent: {
    paddingBottom: 100,
  },
  image: {
    width: 400,
    height: 250,
    backgroundColor: '#334155',
  },
  noImage: {
    width: '100%',
    height: 250,
    backgroundColor: '#334155',
    justifyContent: 'center',
    alignItems: 'center',
  },
  content: {
    padding: 24,
  },
  name: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 12,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 20,
  },
  location: {
    fontSize: 16,
    color: '#94a3b8',
  },
  priceCard: {
    backgroundColor: '#1e293b',
    padding: 20,
    borderRadius: 12,
    marginBottom: 24,
  },
  priceLabel: {
    fontSize: 14,
    color: '#94a3b8',
    marginBottom: 4,
  },
  price: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#10b981',
  },
  pricingReason: {
    fontSize: 14,
    color: '#10b981',
    fontStyle: 'italic',
    marginTop: 8,
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 12,
  },
  description: {
    fontSize: 16,
    color: '#cbd5e1',
    lineHeight: 24,
  },
  amenitiesContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  amenityTag: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: '#1e293b',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
  },
  amenityText: {
    fontSize: 14,
    color: '#cbd5e1',
  },
  contactCard: {
    backgroundColor: '#1e293b',
    padding: 16,
    borderRadius: 12,
    gap: 12,
  },
  contactRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  contactText: {
    fontSize: 16,
    color: '#cbd5e1',
  },
  errorText: {
    fontSize: 18,
    color: '#ffffff',
  },
  footer: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    padding: 24,
    paddingBottom: 32,
    backgroundColor: '#1e293b',
    borderTopWidth: 1,
    borderTopColor: '#334155',
  },
  bookButton: {
    backgroundColor: '#10b981',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  bookButtonText: {
    color: '#ffffff',
    fontSize: 18,
    fontWeight: '600',
  },
});
