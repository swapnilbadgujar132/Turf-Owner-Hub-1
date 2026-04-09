import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  Alert,
  ActivityIndicator,
  TextInput,
} from 'react-native';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import api from '../../../utils/api';

export default function OwnerReports() {
  const router = useRouter();
  const [reportType, setReportType] = useState<'daily' | 'monthly'>('daily');
  const [loading, setLoading] = useState(false);
  const [dailyDate, setDailyDate] = useState('');
  const [monthlyMonth, setMonthlyMonth] = useState('');
  const [monthlyYear, setMonthlyYear] = useState('');
  const [reportData, setReportData] = useState<any>(null);

  const fetchDailyReport = async () => {
    if (!dailyDate) {
      Alert.alert('Error', 'Please enter a date');
      return;
    }

    setLoading(true);
    try {
      const response = await api.get(`/reports/daily?date=${dailyDate}`);
      setReportData(response.data);
    } catch (error: any) {
      Alert.alert('Error', 'Failed to fetch report');
    } finally {
      setLoading(false);
    }
  };

  const fetchMonthlyReport = async () => {
    if (!monthlyMonth || !monthlyYear) {
      Alert.alert('Error', 'Please enter month and year');
      return;
    }

    setLoading(true);
    try {
      const response = await api.get(`/reports/monthly?month=${monthlyMonth}&year=${monthlyYear}`);
      setReportData(response.data);
    } catch (error: any) {
      Alert.alert('Error', 'Failed to fetch report');
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color="#ffffff" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Reports</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.toggleContainer}>
          <TouchableOpacity
            style={[styles.toggleButton, reportType === 'daily' && styles.toggleButtonActive]}
            onPress={() => {
              setReportType('daily');
              setReportData(null);
            }}
          >
            <Text style={[styles.toggleText, reportType === 'daily' && styles.toggleTextActive]}>
              Daily
            </Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.toggleButton, reportType === 'monthly' && styles.toggleButtonActive]}
            onPress={() => {
              setReportType('monthly');
              setReportData(null);
            }}
          >
            <Text style={[styles.toggleText, reportType === 'monthly' && styles.toggleTextActive]}>
              Monthly
            </Text>
          </TouchableOpacity>
        </View>

        {reportType === 'daily' ? (
          <View style={styles.form}>
            <View style={styles.fieldContainer}>
              <Text style={styles.label}>Date (YYYY-MM-DD)</Text>
              <TextInput
                style={styles.input}
                placeholder="2025-07-15"
                placeholderTextColor="#64748b"
                value={dailyDate}
                onChangeText={setDailyDate}
              />
            </View>
            <TouchableOpacity
              style={[styles.fetchButton, loading && styles.fetchButtonDisabled]}
              onPress={fetchDailyReport}
              disabled={loading}
            >
              {loading ? (
                <ActivityIndicator color="#ffffff" />
              ) : (
                <Text style={styles.fetchButtonText}>Get Report</Text>
              )}
            </TouchableOpacity>
          </View>
        ) : (
          <View style={styles.form}>
            <View style={styles.row}>
              <View style={[styles.fieldContainer, { flex: 1 }]}>
                <Text style={styles.label}>Month</Text>
                <TextInput
                  style={styles.input}
                  placeholder="7"
                  placeholderTextColor="#64748b"
                  value={monthlyMonth}
                  onChangeText={setMonthlyMonth}
                  keyboardType="numeric"
                />
              </View>
              <View style={[styles.fieldContainer, { flex: 1 }]}>
                <Text style={styles.label}>Year</Text>
                <TextInput
                  style={styles.input}
                  placeholder="2025"
                  placeholderTextColor="#64748b"
                  value={monthlyYear}
                  onChangeText={setMonthlyYear}
                  keyboardType="numeric"
                />
              </View>
            </View>
            <TouchableOpacity
              style={[styles.fetchButton, loading && styles.fetchButtonDisabled]}
              onPress={fetchMonthlyReport}
              disabled={loading}
            >
              {loading ? (
                <ActivityIndicator color="#ffffff" />
              ) : (
                <Text style={styles.fetchButtonText}>Get Report</Text>
              )}
            </TouchableOpacity>
          </View>
        )}

        {reportData && (
          <View style={styles.reportContainer}>
            <View style={styles.statCard}>
              <Ionicons name="calendar" size={32} color="#10b981" />
              <View style={styles.statInfo}>
                <Text style={styles.statLabel}>Total Bookings</Text>
                <Text style={styles.statValue}>{reportData.totalBookings}</Text>
              </View>
            </View>

            <View style={styles.statCard}>
              <Ionicons name="cash" size={32} color="#10b981" />
              <View style={styles.statInfo}>
                <Text style={styles.statLabel}>Total Revenue</Text>
                <Text style={styles.statValue}>₹{reportData.totalRevenue?.toFixed(2) || 0}</Text>
              </View>
            </View>

            <View style={styles.statCard}>
              <Ionicons name="pricetag" size={32} color="#f59e0b" />
              <View style={styles.statInfo}>
                <Text style={styles.statLabel}>Total Discount</Text>
                <Text style={styles.statValue}>₹{reportData.totalDiscount?.toFixed(2) || 0}</Text>
              </View>
            </View>

            {reportType === 'monthly' && reportData.dailyStats && (
              <View style={styles.dailyStatsContainer}>
                <Text style={styles.sectionTitle}>Daily Breakdown</Text>
                {Object.entries(reportData.dailyStats).map(([date, stats]: [string, any]) => (
                  <View key={date} style={styles.dailyStatCard}>
                    <Text style={styles.dailyStatDate}>{date}</Text>
                    <View style={styles.dailyStatRow}>
                      <Text style={styles.dailyStatText}>Bookings: {stats.bookings}</Text>
                      <Text style={styles.dailyStatText}>Revenue: ₹{stats.revenue.toFixed(2)}</Text>
                    </View>
                  </View>
                ))}
              </View>
            )}
          </View>
        )}
      </ScrollView>

      <View style={styles.bottomNav}>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/owner/turfs')}>
          <Ionicons name="football-outline" size={24} color="#64748b" />
          <Text style={styles.navText}>Turfs</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/owner/bookings')}>
          <Ionicons name="calendar-outline" size={24} color="#64748b" />
          <Text style={styles.navText}>Bookings</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/owner/staff')}>
          <Ionicons name="people-outline" size={24} color="#64748b" />
          <Text style={styles.navText}>Staff</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/owner/reports')}>
          <Ionicons name="stats-chart" size={24} color="#10b981" />
          <Text style={styles.navTextActive}>Reports</Text>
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
    paddingBottom: 100,
  },
  toggleContainer: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 24,
  },
  toggleButton: {
    flex: 1,
    paddingVertical: 12,
    backgroundColor: '#1e293b',
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 2,
    borderColor: '#334155',
  },
  toggleButtonActive: {
    backgroundColor: '#10b981',
    borderColor: '#10b981',
  },
  toggleText: {
    color: '#64748b',
    fontSize: 16,
    fontWeight: '600',
  },
  toggleTextActive: {
    color: '#ffffff',
  },
  form: {
    gap: 16,
    marginBottom: 24,
  },
  row: {
    flexDirection: 'row',
    gap: 12,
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
  fetchButton: {
    backgroundColor: '#10b981',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  fetchButtonDisabled: {
    opacity: 0.6,
  },
  fetchButtonText: {
    color: '#ffffff',
    fontSize: 18,
    fontWeight: '600',
  },
  reportContainer: {
    gap: 16,
  },
  statCard: {
    backgroundColor: '#1e293b',
    padding: 20,
    borderRadius: 12,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 16,
  },
  statInfo: {
    flex: 1,
  },
  statLabel: {
    fontSize: 14,
    color: '#94a3b8',
    marginBottom: 4,
  },
  statValue: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#ffffff',
  },
  dailyStatsContainer: {
    marginTop: 8,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 12,
  },
  dailyStatCard: {
    backgroundColor: '#1e293b',
    padding: 16,
    borderRadius: 12,
    marginBottom: 8,
  },
  dailyStatDate: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#10b981',
    marginBottom: 8,
  },
  dailyStatRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  dailyStatText: {
    fontSize: 14,
    color: '#cbd5e1',
  },
  bottomNav: {
    flexDirection: 'row',
    backgroundColor: '#1e293b',
    paddingVertical: 12,
    paddingBottom: 24,
    borderTopWidth: 1,
    borderTopColor: '#334155',
  },
  navItem: {
    flex: 1,
    alignItems: 'center',
    gap: 4,
  },
  navText: {
    fontSize: 12,
    color: '#64748b',
  },
  navTextActive: {
    fontSize: 12,
    color: '#10b981',
    fontWeight: '600',
  },
});
