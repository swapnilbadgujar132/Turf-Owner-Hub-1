import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Ionicons } from '@expo/vector-icons';
import api from '../../../utils/api';

export default function BookTurf() {
  const router = useRouter();
  const { id } = useLocalSearchParams();
  const [turf, setTurf] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [booking, setBooking] = useState(false);
  const [formData, setFormData] = useState({
    customerName: '',
    customerPhone: '',
    date: '',
    startTime: '',
    endTime: '',
    paymentMethod: 'online' as 'online' | 'cash',
  });
  const [calculatedPrice, setCalculatedPrice] = useState(0);

  useEffect(() => {
    fetchTurf();
    loadUserData();
  }, [id]);

  const loadUserData = async () => {
    try {
      const response = await api.get('/auth/me');
      setFormData((prev) => ({
        ...prev,
        customerName: response.data.name,
        customerPhone: response.data.phone,
      }));
    } catch (error) {
      console.error('Error loading user data:', error);
    }
  };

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

  useEffect(() => {
    calculatePrice();
  }, [formData.startTime, formData.endTime, turf]);

  const calculatePrice = () => {
    if (!formData.startTime || !formData.endTime || !turf) {
      setCalculatedPrice(0);
      return;
    }

    const [startHour, startMin] = formData.startTime.split(':').map(Number);
    const [endHour, endMin] = formData.endTime.split(':').map(Number);
    
    if (isNaN(startHour) || isNaN(endHour)) {
      setCalculatedPrice(0);
      return;
    }

    const duration = (endHour * 60 + endMin - startHour * 60 - startMin) / 60;
    if (duration > 0) {
      setCalculatedPrice(duration * turf.pricePerHour);
    } else {
      setCalculatedPrice(0);
    }
  };

  const handleBook = async () => {
    if (!formData.customerName || !formData.customerPhone || !formData.date || !formData.startTime || !formData.endTime) {
      Alert.alert('Error', 'Please fill all fields');
      return;
    }

    if (calculatedPrice <= 0) {
      Alert.alert('Error', 'Invalid time range');
      return;
    }

    setBooking(true);
    try {
      const userId = await AsyncStorage.getItem('userId');
      
      await api.post('/bookings', {
        turfId: id,
        customerId: userId,
        customerName: formData.customerName,
        customerPhone: formData.customerPhone,
        date: formData.date,
        startTime: formData.startTime,
        endTime: formData.endTime,
        paymentMethod: formData.paymentMethod,
        discount: 0,
        discountReason: '',
      });

      Alert.alert('Success', 'Booking confirmed!', [
        {
          text: 'OK',
          onPress: () => router.push('/customer/bookings'),
        },
      ]);
    } catch (error: any) {
      Alert.alert('Booking Failed', error.response?.data?.detail || 'Something went wrong');
    } finally {
      setBooking(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color="#10b981" />
      </View>
    );
  }

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
    >
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color="#ffffff" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Book Turf</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.turfInfo}>
          <Text style={styles.turfName}>{turf?.name}</Text>
          <Text style={styles.turfPrice}>₹{turf?.pricePerHour}/hour</Text>
        </View>

        <View style={styles.form}>
          <View style={styles.fieldContainer}>
            <Text style={styles.label}>Your Name *</Text>
            <TextInput
              style={styles.input}
              placeholder="Enter your name"
              placeholderTextColor="#64748b"
              value={formData.customerName}
              onChangeText={(text) => setFormData({ ...formData, customerName: text })}
            />
          </View>

          <View style={styles.fieldContainer}>
            <Text style={styles.label}>Phone Number *</Text>
            <TextInput
              style={styles.input}
              placeholder="Enter phone number"
              placeholderTextColor="#64748b"
              value={formData.customerPhone}
              onChangeText={(text) => setFormData({ ...formData, customerPhone: text })}
              keyboardType="phone-pad"
            />
          </View>

          <View style={styles.fieldContainer}>
            <Text style={styles.label}>Date * (YYYY-MM-DD)</Text>
            <TextInput
              style={styles.input}
              placeholder="2025-07-15"
              placeholderTextColor="#64748b"
              value={formData.date}
              onChangeText={(text) => setFormData({ ...formData, date: text })}
            />
          </View>

          <View style={styles.fieldContainer}>
            <Text style={styles.label}>Start Time * (HH:MM)</Text>
            <TextInput
              style={styles.input}
              placeholder="14:00"
              placeholderTextColor="#64748b"
              value={formData.startTime}
              onChangeText={(text) => setFormData({ ...formData, startTime: text })}
            />
          </View>

          <View style={styles.fieldContainer}>
            <Text style={styles.label}>End Time * (HH:MM)</Text>
            <TextInput
              style={styles.input}
              placeholder="16:00"
              placeholderTextColor="#64748b"
              value={formData.endTime}
              onChangeText={(text) => setFormData({ ...formData, endTime: text })}
            />
          </View>

          <View style={styles.fieldContainer}>
            <Text style={styles.label}>Payment Method</Text>
            <View style={styles.paymentMethods}>
              <TouchableOpacity
                style={[
                  styles.paymentButton,
                  formData.paymentMethod === 'online' && styles.paymentButtonActive,
                ]}
                onPress={() => setFormData({ ...formData, paymentMethod: 'online' })}
              >
                <Ionicons
                  name="card"
                  size={20}
                  color={formData.paymentMethod === 'online' ? '#ffffff' : '#64748b'}
                />
                <Text
                  style={[
                    styles.paymentText,
                    formData.paymentMethod === 'online' && styles.paymentTextActive,
                  ]}
                >
                  Online
                </Text>
              </TouchableOpacity>

              <TouchableOpacity
                style={[
                  styles.paymentButton,
                  formData.paymentMethod === 'cash' && styles.paymentButtonActive,
                ]}
                onPress={() => setFormData({ ...formData, paymentMethod: 'cash' })}
              >
                <Ionicons
                  name="cash"
                  size={20}
                  color={formData.paymentMethod === 'cash' ? '#ffffff' : '#64748b'}
                />
                <Text
                  style={[
                    styles.paymentText,
                    formData.paymentMethod === 'cash' && styles.paymentTextActive,
                  ]}
                >
                  Cash
                </Text>
              </TouchableOpacity>
            </View>
          </View>

          {calculatedPrice > 0 && (
            <View style={styles.priceCard}>
              <Text style={styles.totalLabel}>Total Amount</Text>
              <Text style={styles.totalPrice}>₹{calculatedPrice.toFixed(2)}</Text>
            </View>
          )}

          <TouchableOpacity
            style={[styles.bookButton, booking && styles.bookButtonDisabled]}
            onPress={handleBook}
            disabled={booking}
          >
            {booking ? (
              <ActivityIndicator color="#ffffff" />
            ) : (
              <Text style={styles.bookButtonText}>Confirm Booking</Text>
            )}
          </TouchableOpacity>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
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
    padding: 24,
  },
  turfInfo: {
    backgroundColor: '#1e293b',
    padding: 20,
    borderRadius: 12,
    marginBottom: 24,
  },
  turfName: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 8,
  },
  turfPrice: {
    fontSize: 16,
    color: '#10b981',
  },
  form: {
    gap: 20,
  },
  fieldContainer: {
    gap: 8,
  },
  label: {
    fontSize: 16,
    fontWeight: '600',
    color: '#ffffff',
  },
  input: {
    backgroundColor: '#1e293b',
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    color: '#ffffff',
    fontSize: 16,
    borderWidth: 1,
    borderColor: '#334155',
  },
  paymentMethods: {
    flexDirection: 'row',
    gap: 12,
  },
  paymentButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    paddingVertical: 16,
    backgroundColor: '#1e293b',
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#334155',
  },
  paymentButtonActive: {
    backgroundColor: '#10b981',
    borderColor: '#10b981',
  },
  paymentText: {
    color: '#64748b',
    fontSize: 16,
    fontWeight: '600',
  },
  paymentTextActive: {
    color: '#ffffff',
  },
  priceCard: {
    backgroundColor: '#1e293b',
    padding: 20,
    borderRadius: 12,
    alignItems: 'center',
  },
  totalLabel: {
    fontSize: 14,
    color: '#94a3b8',
    marginBottom: 8,
  },
  totalPrice: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#10b981',
  },
  bookButton: {
    backgroundColor: '#10b981',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
    marginTop: 8,
  },
  bookButtonDisabled: {
    opacity: 0.6,
  },
  bookButtonText: {
    color: '#ffffff',
    fontSize: 18,
    fontWeight: '600',
  },
});
