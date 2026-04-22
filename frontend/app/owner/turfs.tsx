import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  RefreshControl,
  Image,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { useRouter } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Ionicons } from '@expo/vector-icons';
import api from '../utils';
import LocationText from '../../components/LocationText';

export default function OwnerTurfs() {
  const router = useRouter();
  const [turfs, setTurfs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const fetchTurfs = async () => {
    try {
      const response = await api.get('/turfs/my-turfs');
      setTurfs(response.data);
    } catch (error: any) {
      Alert.alert('Error', 'Failed to fetch turfs');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchTurfs();
  }, []);

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    fetchTurfs();
  }, []);

  const handleLogout = async () => {
    Alert.alert('Logout', 'Are you sure you want to logout?', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Logout',
        style: 'destructive',
        onPress: async () => {
          await AsyncStorage.clear();
          router.replace('/');
        },
      },
    ]);
  };

  const renderTurf = ({ item }: any) => (
    <TouchableOpacity
      style={styles.turfCard}
      onPress={() => router.push(`/owner/turf-details?id=${item.id}`)}
    >
      {item.images && item.images.length > 0 ? (
        <Image source={{ uri: item.images[0] }} style={styles.turfImage} />
      ) : (
        <View style={styles.noImage}>
          <Ionicons name="image-outline" size={40} color="#64748b" />
        </View>
      )}
      <View style={styles.turfInfo}>
        <Text style={styles.turfName}>{item.name}</Text>
        <View style={styles.turfLocation}>
          <LocationText location={item.location} />
        </View>
        <View style={styles.turfFooter}>
          <Text style={styles.turfPrice}>₹{item.pricePerHour}/hr</Text>
          <View style={[styles.statusBadge, item.isActive ? styles.activeBadge : styles.inactiveBadge]}>
            <Text style={styles.statusText}>{item.isActive ? 'Active' : 'Inactive'}</Text>
          </View>
        </View>
      </View>
    </TouchableOpacity>
  );

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color="#10b981" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <View>
          <Text style={styles.headerTitle}>My Turfs</Text>
          <Text style={styles.headerSubtitle}>{turfs.length} turfs</Text>
        </View>
        <TouchableOpacity onPress={handleLogout} style={styles.logoutButton}>
          <Ionicons name="log-out-outline" size={24} color="#ef4444" />
        </TouchableOpacity>
      </View>

      <FlatList
        data={turfs}
        renderItem={renderTurf}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            tintColor="#10b981"
          />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="football-outline" size={64} color="#64748b" />
            <Text style={styles.emptyText}>No turfs yet</Text>
            <Text style={styles.emptySubtext}>Create your first turf</Text>
          </View>
        }
      />

      <TouchableOpacity
        style={styles.fab}
        onPress={() => router.push('/owner/create-turf')}
      >
        <Ionicons name="add" size={28} color="#ffffff" />
      </TouchableOpacity>

      <View style={styles.bottomNav}>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/owner/turfs')}>
          <Ionicons name="football" size={24} color="#10b981" />
          <Text style={styles.navTextActive}>Turfs</Text>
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
          <Ionicons name="stats-chart-outline" size={24} color="#64748b" />
          <Text style={styles.navText}>Reports</Text>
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
  headerTitle: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#ffffff',
  },
  headerSubtitle: {
    fontSize: 14,
    color: '#94a3b8',
    marginTop: 4,
  },
  logoutButton: {
    padding: 8,
  },
  list: {
    padding: 16,
    paddingBottom: 100,
  },
  turfCard: {
    backgroundColor: '#1e293b',
    borderRadius: 16,
    marginBottom: 16,
    overflow: 'hidden',
  },
  turfImage: {
    width: '100%',
    height: 180,
    backgroundColor: '#334155',
  },
  noImage: {
    width: '100%',
    height: 180,
    backgroundColor: '#334155',
    justifyContent: 'center',
    alignItems: 'center',
  },
  turfInfo: {
    padding: 16,
  },
  turfName: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 8,
  },
  turfLocation: {
    fontSize: 14,
    color: '#94a3b8',
    marginBottom: 12,
  },
  turfFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  turfPrice: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#10b981',
  },
  statusBadge: {
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
  },
  activeBadge: {
    backgroundColor: '#10b98120',
  },
  inactiveBadge: {
    backgroundColor: '#ef444420',
  },
  statusText: {
    fontSize: 12,
    fontWeight: '600',
    color: '#10b981',
  },
  emptyContainer: {
    alignItems: 'center',
    marginTop: 100,
  },
  emptyText: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#ffffff',
    marginTop: 16,
  },
  emptySubtext: {
    fontSize: 14,
    color: '#94a3b8',
    marginTop: 8,
  },
  fab: {
    position: 'absolute',
    right: 24,
    bottom: 100,
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: '#10b981',
    justifyContent: 'center',
    alignItems: 'center',
    elevation: 4,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 4,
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
