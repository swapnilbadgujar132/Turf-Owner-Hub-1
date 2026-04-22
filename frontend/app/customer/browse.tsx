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
  TextInput,
} from 'react-native';
import { useRouter } from 'expo-router';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { Ionicons } from '@expo/vector-icons';
import api from '../utils';
import LocationText, { formatLocation } from '../../components/LocationText';

export default function CustomerBrowse() {
  const router = useRouter();
  const [turfs, setTurfs] = useState([]);
  const [filteredTurfs, setFilteredTurfs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const fetchTurfs = async () => {
    try {
      const response = await api.get('/turfs');
      setTurfs(response.data);
      setFilteredTurfs(response.data);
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

  useEffect(() => {
    if (searchQuery.trim() === '') {
      setFilteredTurfs(turfs);
    } else {
      const filtered = turfs.filter(
        (turf: any) =>
          (turf.name || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
          formatLocation(turf.location, true, '').toLowerCase().includes(searchQuery.toLowerCase())
      );
      setFilteredTurfs(filtered);
    }
  }, [searchQuery, turfs]);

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
      onPress={() => router.push(`/customer/turf-details?id=${item.id}`)}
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
        {item.pricingReason ? (
          <Text style={styles.pricingReason} numberOfLines={2}>
            {item.pricingReason}
          </Text>
        ) : null}
        <View style={styles.turfFooter}>
          <Text style={styles.turfPrice}>₹{item.pricePerHour}/hr</Text>
          <TouchableOpacity
            style={styles.bookButton}
            onPress={() => router.push(`/customer/turf-details?id=${item.id}`)}
          >
            <Text style={styles.bookButtonText}>View Details</Text>
          </TouchableOpacity>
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
        <View style={{ flex: 1 }}>
          <Text style={styles.headerTitle}>Browse Turfs</Text>
          <Text style={styles.headerSubtitle}>{filteredTurfs.length} available</Text>
        </View>
        <TouchableOpacity onPress={handleLogout} style={styles.logoutButton}>
          <Ionicons name="log-out-outline" size={24} color="#ef4444" />
        </TouchableOpacity>
      </View>

      <View style={styles.searchContainer}>
        <Ionicons name="search" size={20} color="#64748b" style={styles.searchIcon} />
        <TextInput
          style={styles.searchInput}
          placeholder="Search turfs..."
          placeholderTextColor="#64748b"
          value={searchQuery}
          onChangeText={setSearchQuery}
        />
        {searchQuery.length > 0 && (
          <TouchableOpacity onPress={() => setSearchQuery('')}>
            <Ionicons name="close-circle" size={20} color="#64748b" />
          </TouchableOpacity>
        )}
      </View>

      <FlatList
        data={filteredTurfs}
        renderItem={renderTurf}
        keyExtractor={(item: any) => item.id}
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
            <Ionicons name="search-outline" size={64} color="#64748b" />
            <Text style={styles.emptyText}>No turfs found</Text>
            <Text style={styles.emptySubtext}>Try adjusting your search</Text>
          </View>
        }
      />

      <View style={styles.bottomNav}>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/customer/browse')}>
          <Ionicons name="football" size={24} color="#10b981" />
          <Text style={styles.navTextActive}>Browse</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/customer/bookings')}>
          <Ionicons name="calendar-outline" size={24} color="#64748b" />
          <Text style={styles.navText}>My Bookings</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/customer/wallet')}>
          <Ionicons name="wallet-outline" size={24} color="#64748b" />
          <Text style={styles.navText}>Wallet</Text>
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
  searchContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1e293b',
    margin: 16,
    marginBottom: 8,
    paddingHorizontal: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#334155',
  },
  searchIcon: {
    marginRight: 12,
  },
  searchInput: {
    flex: 1,
    paddingVertical: 14,
    color: '#ffffff',
    fontSize: 16,
  },
  list: {
    padding: 16,
    paddingTop: 8,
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
    marginBottom: 8,
  },
  pricingReason: {
    fontSize: 13,
    color: '#10b981',
    fontStyle: 'italic',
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
  bookButton: {
    backgroundColor: '#10b981',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 8,
  },
  bookButtonText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '600',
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
