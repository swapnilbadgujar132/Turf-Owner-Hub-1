import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  TextInput,
  Alert,
  ActivityIndicator,
  Modal,
} from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import api from '../utils';
import i18n from '../../i18n/i18n.config';

export default function EnhancedBookTurf() {
  const router = useRouter();
  const { id } = useLocalSearchParams();
  const [turf, setTurf] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [slots, setSlots] = useState([]);
  const [selectedSlots, setSelectedSlots] = useState<any[]>([]);
  const [selectedDate, setSelectedDate] = useState('');
  const [customerName, setCustomerName] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [couponCode, setCouponCode] = useState('');
  const [paymentType, setPaymentType] = useState<'full' | 'advance' | 'wallet'>('full');
  const [paymentMethod, setPaymentMethod] = useState<'online' | 'cash' | 'wallet'>('online');
  const [useWallet, setUseWallet] = useState(false);
  const [walletBalance, setWalletBalance] = useState(0);
  const [booking, setBooking] = useState(false);
  const [discount, setDiscount] = useState(0);
  const [lockTimer, setLockTimer] = useState(0);
  const [showPaymentModal, setShowPaymentModal] = useState(false);

  useEffect(() => {
    fetchTurf();
    loadUserData();
    loadWalletBalance();
    // Set today's date
    const today = new Date().toISOString().split('T')[0];
    setSelectedDate(today);
  }, [id]);

  useEffect(() => {
    if (selectedDate) {
      fetchSlots();
    }
  }, [selectedDate]);

  useEffect(() => {
    if (lockTimer > 0) {
      const timer = setTimeout(() => setLockTimer(lockTimer - 1), 1000);
      return () => clearTimeout(timer);
    }
  }, [lockTimer]);

  const loadUserData = async () => {
    try {
      const response = await api.get('/auth/me');
      setCustomerName(response.data.name);
      setCustomerPhone(response.data.phone);
    } catch (error) {
      console.error('Error loading user data:', error);
    }
  };

  const loadWalletBalance = async () => {
    try {
      const response = await api.get('/wallet/balance');
      setWalletBalance(response.data.balance);
    } catch (error) {
      console.error('Error loading wallet:', error);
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

  const fetchSlots = async () => {
    try {
      const response = await api.get(`/slots/available/${id}?date=${selectedDate}`);
      setSlots(response.data.slots);
    } catch (error) {
      console.error('Error fetching slots:', error);
    }
  };

  const toggleSlot = (slot: any) => {
    if (slot.status === 'booked') {
      Alert.alert('Unavailable', 'This slot is already booked');
      return;
    }

    const isSelected = selectedSlots.some(
      (s) => s.startTime === slot.startTime && s.endTime === slot.endTime
    );

    if (isSelected) {
      setSelectedSlots(selectedSlots.filter(
        (s) => s.startTime !== slot.startTime || s.endTime !== slot.endTime
      ));
    } else {
      setSelectedSlots([...selectedSlots, {
        date: selectedDate,
        startTime: slot.startTime,
        endTime: slot.endTime,
      }]);
    }
  };

  const lockSlots = async () => {
    if (selectedSlots.length === 0) {
      Alert.alert('Error', 'Please select at least one slot');
      return;
    }

    try {
      await api.post('/slots/lock', {
        turfId: id,
        slots: selectedSlots,
      });
      setLockTimer(300); // 5 minutes
      Alert.alert('Success', 'Slots locked for 5 minutes. Complete your booking!');
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to lock slots');
    }
  };

  const applyCoupon = async () => {
    if (!couponCode) return;

    try {
      const response = await api.get(`/coupons/validate/${couponCode}`);
      const coupon = response.data;
      
      const totalPrice = selectedSlots.length * (turf?.pricePerHour || 0);
      
      if (coupon.discountType === 'percentage') {
        let discountAmt = (totalPrice * coupon.discountValue) / 100;
        if (coupon.maxDiscount) {
          discountAmt = Math.min(discountAmt, coupon.maxDiscount);
        }
        setDiscount(discountAmt);
      } else {
        setDiscount(coupon.discountValue);
      }
      
      Alert.alert('Success', `Coupon applied! You saved ₹${discount.toFixed(2)}`);
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Invalid coupon code');
    }
  };

  const calculateTotal = () => {
    const originalPrice = selectedSlots.length * (turf?.pricePerHour || 0);
    const finalPrice = originalPrice - discount;
    const advanceAmount = turf?.advancePayment || finalPrice * 0.3;
    
    return {
      original: originalPrice,
      discount,
      final: finalPrice,
      advance: advanceAmount,
      payable: paymentType === 'advance' ? advanceAmount : finalPrice,
    };
  };

  const handleBooking = async () => {
    if (selectedSlots.length === 0) {
      Alert.alert('Error', 'Please select slots');
      return;
    }

    if (!customerName || !customerPhone) {
      Alert.alert('Error', 'Please fill customer details');
      return;
    }

    if (paymentMethod === 'wallet') {
      const total = calculateTotal();
      if (walletBalance < total.payable) {
        Alert.alert('Insufficient Balance', 'Please add money to wallet or choose another payment method');
        return;
      }
    }

    setBooking(true);
    try {
      const userId = await AsyncStorage.getItem('userId');
      
      const response = await api.post('/bookings/create', {
        turfId: id,
        slots: selectedSlots,
        customerId: userId,
        customerName,
        customerPhone,
        paymentType,
        paymentMethod,
        useWallet: paymentMethod === 'wallet',
        couponCode: couponCode || undefined,
      });

      if (paymentMethod === 'online') {
        // Show payment modal for Razorpay
        setShowPaymentModal(true);
        Alert.alert('Payment Required', `Complete payment of ₹${calculateTotal().payable}. Razorpay integration pending in test mode.`);
      } else {
        Alert.alert('Success', 'Booking confirmed!', [
          { text: 'OK', onPress: () => router.push('/customer/bookings') },
        ]);
      }
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Booking failed');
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

  const total = calculateTotal();

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()}>
          <Ionicons name="arrow-back" size={24} color="#ffffff" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>{i18n.t('bookNow')}</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.turfInfo}>
          <Text style={styles.turfName}>{turf?.name}</Text>
          <Text style={styles.turfPrice}>₹{turf?.pricePerHour}/hour</Text>
        </View>

        {/* Date Selection */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>{i18n.t('selectDate')}</Text>
          <TextInput
            style={styles.dateInput}
            value={selectedDate}
            onChangeText={setSelectedDate}
            placeholder="YYYY-MM-DD"
            placeholderTextColor="#64748b"
          />
        </View>

        {/* Slot Selection */}
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>{i18n.t('selectSlots')}</Text>
            {lockTimer > 0 && (
              <View style={styles.timerBadge}>
                <Ionicons name="time" size={16} color="#f59e0b" />
                <Text style={styles.timerText}>
                  {Math.floor(lockTimer / 60)}:{(lockTimer % 60).toString().padStart(2, '0')}
                </Text>
              </View>
            )}
          </View>
          
          <View style={styles.slotsGrid}>
            {slots.map((slot: any, index) => {
              const isSelected = selectedSlots.some(
                (s) => s.startTime === slot.startTime && s.endTime === slot.endTime
              );
              const isBooked = slot.status === 'booked';
              const isLocked = slot.status === 'locked';

              return (
                <TouchableOpacity
                  key={index}
                  style={[
                    styles.slotCard,
                    isSelected && styles.slotSelected,
                    isBooked && styles.slotBooked,
                    isLocked && styles.slotLocked,
                  ]}
                  onPress={() => toggleSlot(slot)}
                  disabled={isBooked}
                >
                  <Text style={[
                    styles.slotTime,
                    isSelected && styles.slotTimeSelected,
                    isBooked && styles.slotTimeBooked,
                  ]}>
                    {slot.startTime}
                  </Text>
                  <Text style={[
                    styles.slotStatus,
                    isSelected && styles.slotTimeSelected,
                  ]}>
                    {isBooked ? 'Booked' : isLocked ? 'Locked' : isSelected ? 'Selected' : 'Available'}
                  </Text>
                </TouchableOpacity>
              );
            })}
          </View>

          {selectedSlots.length > 0 && lockTimer === 0 && (
            <TouchableOpacity style={styles.lockButton} onPress={lockSlots}>
              <Ionicons name="lock-closed" size={20} color="#ffffff" />
              <Text style={styles.lockButtonText}>Lock Slots (5 min)</Text>
            </TouchableOpacity>
          )}
        </View>

        {/* Customer Details */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Customer Details</Text>
          <TextInput
            style={styles.input}
            placeholder="Name"
            placeholderTextColor="#64748b"
            value={customerName}
            onChangeText={setCustomerName}
          />
          <TextInput
            style={styles.input}
            placeholder="Phone"
            placeholderTextColor="#64748b"
            value={customerPhone}
            onChangeText={setCustomerPhone}
            keyboardType="phone-pad"
          />
        </View>

        {/* Coupon */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>{i18n.t('coupon')}</Text>
          <View style={styles.couponContainer}>
            <TextInput
              style={styles.couponInput}
              placeholder="Enter coupon code"
              placeholderTextColor="#64748b"
              value={couponCode}
              onChangeText={setCouponCode}
            />
            <TouchableOpacity style={styles.applyButton} onPress={applyCoupon}>
              <Text style={styles.applyButtonText}>Apply</Text>
            </TouchableOpacity>
          </View>
        </View>

        {/* Payment Type */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Payment Type</Text>
          <View style={styles.paymentTypes}>
            <TouchableOpacity
              style={[styles.paymentTypeBtn, paymentType === 'full' && styles.paymentTypeBtnActive]}
              onPress={() => setPaymentType('full')}
            >
              <Text style={[styles.paymentTypeText, paymentType === 'full' && styles.paymentTypeTextActive]}>
                Full Payment
              </Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.paymentTypeBtn, paymentType === 'advance' && styles.paymentTypeBtnActive]}
              onPress={() => setPaymentType('advance')}
            >
              <Text style={[styles.paymentTypeText, paymentType === 'advance' && styles.paymentTypeTextActive]}>
                Advance
              </Text>
            </TouchableOpacity>
          </View>
        </View>

        {/* Payment Method */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Payment Method</Text>
          <View style={styles.paymentMethods}>
            <TouchableOpacity
              style={[styles.paymentMethodBtn, paymentMethod === 'online' && styles.paymentMethodBtnActive]}
              onPress={() => setPaymentMethod('online')}
            >
              <Ionicons name="card" size={24} color={paymentMethod === 'online' ? '#ffffff' : '#64748b'} />
              <Text style={[styles.paymentMethodText, paymentMethod === 'online' && styles.paymentMethodTextActive]}>
                Online
              </Text>
            </TouchableOpacity>
            
            <TouchableOpacity
              style={[styles.paymentMethodBtn, paymentMethod === 'wallet' && styles.paymentMethodBtnActive]}
              onPress={() => setPaymentMethod('wallet')}
            >
              <Ionicons name="wallet" size={24} color={paymentMethod === 'wallet' ? '#ffffff' : '#64748b'} />
              <Text style={[styles.paymentMethodText, paymentMethod === 'wallet' && styles.paymentMethodTextActive]}>
                Wallet
              </Text>
              <Text style={styles.walletBalanceText}>₹{walletBalance.toFixed(2)}</Text>
            </TouchableOpacity>
            
            <TouchableOpacity
              style={[styles.paymentMethodBtn, paymentMethod === 'cash' && styles.paymentMethodBtnActive]}
              onPress={() => setPaymentMethod('cash')}
            >
              <Ionicons name="cash" size={24} color={paymentMethod === 'cash' ? '#ffffff' : '#64748b'} />
              <Text style={[styles.paymentMethodText, paymentMethod === 'cash' && styles.paymentMethodTextActive]}>
                Cash
              </Text>
            </TouchableOpacity>
          </View>
        </View>

        {/* Price Summary */}
        <View style={styles.priceCard}>
          <Text style={styles.priceCardTitle}>Price Summary</Text>
          <View style={styles.priceRow}>
            <Text style={styles.priceLabel}>Original Price:</Text>
            <Text style={styles.priceValue}>₹{total.original.toFixed(2)}</Text>
          </View>
          {discount > 0 && (
            <View style={styles.priceRow}>
              <Text style={styles.priceLabel}>Discount:</Text>
              <Text style={styles.discountValue}>-₹{discount.toFixed(2)}</Text>
            </View>
          )}
          <View style={styles.divider} />
          <View style={styles.priceRow}>
            <Text style={styles.totalLabel}>Total Amount:</Text>
            <Text style={styles.totalValue}>₹{total.final.toFixed(2)}</Text>
          </View>
          {paymentType === 'advance' && (
            <View style={styles.priceRow}>
              <Text style={styles.priceLabel}>Pay Now (Advance):</Text>
              <Text style={styles.advanceValue}>₹{total.advance.toFixed(2)}</Text>
            </View>
          )}
        </View>

        <TouchableOpacity
          style={[styles.bookButton, booking && styles.bookButtonDisabled]}
          onPress={handleBooking}
          disabled={booking || selectedSlots.length === 0}
        >
          {booking ? (
            <ActivityIndicator color="#ffffff" />
          ) : (
            <Text style={styles.bookButtonText}>
              {paymentMethod === 'cash' ? 'Confirm Booking' : `Pay ₹${total.payable.toFixed(2)}`}
            </Text>
          )}
        </TouchableOpacity>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0f172a' },
  centered: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#0f172a' },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 24,
    paddingTop: 56,
    backgroundColor: '#1e293b',
  },
  headerTitle: { fontSize: 20, fontWeight: 'bold', color: '#ffffff' },
  scrollContent: { padding: 16, paddingBottom: 40 },
  turfInfo: {
    backgroundColor: '#1e293b',
    padding: 20,
    borderRadius: 12,
    marginBottom: 16,
  },
  turfName: { fontSize: 20, fontWeight: 'bold', color: '#ffffff', marginBottom: 8 },
  turfPrice: { fontSize: 16, color: '#10b981' },
  section: { marginBottom: 20 },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  sectionTitle: { fontSize: 18, fontWeight: 'bold', color: '#ffffff', marginBottom: 12 },
  dateInput: {
    backgroundColor: '#1e293b',
    borderRadius: 12,
    padding: 16,
    color: '#ffffff',
    fontSize: 16,
    borderWidth: 1,
    borderColor: '#334155',
  },
  slotsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  slotCard: {
    width: '31%',
    backgroundColor: '#1e293b',
    padding: 12,
    borderRadius: 8,
    borderWidth: 2,
    borderColor: '#334155',
    alignItems: 'center',
  },
  slotSelected: {
    backgroundColor: '#10b981',
    borderColor: '#10b981',
  },
  slotBooked: {
    backgroundColor: '#ef4444',
    borderColor: '#ef4444',
    opacity: 0.6,
  },
  slotLocked: {
    backgroundColor: '#f59e0b',
    borderColor: '#f59e0b',
    opacity: 0.7,
  },
  slotTime: { fontSize: 14, fontWeight: '600', color: '#ffffff', marginBottom: 4 },
  slotTimeSelected: { color: '#ffffff' },
  slotTimeBooked: { color: '#ffffff' },
  slotStatus: { fontSize: 10, color: '#94a3b8' },
  timerBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#f59e0b20',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 12,
    gap: 4,
  },
  timerText: { color: '#f59e0b', fontSize: 14, fontWeight: '600' },
  lockButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#f59e0b',
    padding: 12,
    borderRadius: 8,
    marginTop: 12,
    gap: 8,
  },
  lockButtonText: { color: '#ffffff', fontSize: 14, fontWeight: '600' },
  input: {
    backgroundColor: '#1e293b',
    borderRadius: 12,
    padding: 16,
    color: '#ffffff',
    fontSize: 16,
    borderWidth: 1,
    borderColor: '#334155',
    marginBottom: 12,
  },
  couponContainer: { flexDirection: 'row', gap: 8 },
  couponInput: {
    flex: 1,
    backgroundColor: '#1e293b',
    borderRadius: 12,
    padding: 16,
    color: '#ffffff',
    fontSize: 16,
    borderWidth: 1,
    borderColor: '#334155',
  },
  applyButton: {
    backgroundColor: '#10b981',
    paddingHorizontal: 24,
    borderRadius: 12,
    justifyContent: 'center',
  },
  applyButtonText: { color: '#ffffff', fontSize: 14, fontWeight: '600' },
  paymentTypes: { flexDirection: 'row', gap: 12 },
  paymentTypeBtn: {
    flex: 1,
    padding: 16,
    backgroundColor: '#1e293b',
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 2,
    borderColor: '#334155',
  },
  paymentTypeBtnActive: {
    backgroundColor: '#10b981',
    borderColor: '#10b981',
  },
  paymentTypeText: { color: '#94a3b8', fontSize: 14, fontWeight: '600' },
  paymentTypeTextActive: { color: '#ffffff' },
  paymentMethods: { flexDirection: 'row', gap: 8 },
  paymentMethodBtn: {
    flex: 1,
    padding: 12,
    backgroundColor: '#1e293b',
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 2,
    borderColor: '#334155',
    gap: 4,
  },
  paymentMethodBtnActive: {
    backgroundColor: '#10b981',
    borderColor: '#10b981',
  },
  paymentMethodText: { color: '#94a3b8', fontSize: 12, fontWeight: '600' },
  paymentMethodTextActive: { color: '#ffffff' },
  walletBalanceText: { fontSize: 10, color: '#64748b' },
  priceCard: {
    backgroundColor: '#1e293b',
    padding: 20,
    borderRadius: 12,
    marginBottom: 20,
  },
  priceCardTitle: { fontSize: 16, fontWeight: 'bold', color: '#ffffff', marginBottom: 12 },
  priceRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
  },
  priceLabel: { fontSize: 14, color: '#94a3b8' },
  priceValue: { fontSize: 14, color: '#ffffff' },
  discountValue: { fontSize: 14, color: '#10b981', fontWeight: '600' },
  divider: {
    height: 1,
    backgroundColor: '#334155',
    marginVertical: 12,
  },
  totalLabel: { fontSize: 16, fontWeight: 'bold', color: '#ffffff' },
  totalValue: { fontSize: 18, fontWeight: 'bold', color: '#10b981' },
  advanceValue: { fontSize: 16, fontWeight: 'bold', color: '#f59e0b' },
  bookButton: {
    backgroundColor: '#10b981',
    padding: 18,
    borderRadius: 12,
    alignItems: 'center',
  },
  bookButtonDisabled: { opacity: 0.6 },
  bookButtonText: { color: '#ffffff', fontSize: 18, fontWeight: '600' },
});