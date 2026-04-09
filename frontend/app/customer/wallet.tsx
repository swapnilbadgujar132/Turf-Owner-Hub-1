import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  TextInput,
  Alert,
  ActivityIndicator,
  RefreshControl,
} from 'react-native';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import api from '../utils';
import i18n from '../../i18n/i18n.config';

export default function Wallet() {
  const router = useRouter();
  const [balance, setBalance] = useState(0);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [addAmount, setAddAmount] = useState('');
  const [addingMoney, setAddingMoney] = useState(false);

  useEffect(() => {
    fetchWalletData();
  }, []);

  const fetchWalletData = async () => {
    try {
      const [balanceRes, txnRes] = await Promise.all([
        api.get('/wallet/balance'),
        api.get('/wallet/transactions'),
      ]);
      setBalance(balanceRes.data.balance);
      setTransactions(txnRes.data);
    } catch (error: any) {
      Alert.alert('Error', 'Failed to fetch wallet data');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleAddMoney = async () => {
    const amount = parseFloat(addAmount);
    if (!amount || amount <= 0) {
      Alert.alert('Error', 'Please enter a valid amount');
      return;
    }

    setAddingMoney(true);
    try {
      const response = await api.post('/wallet/add', {
        amount,
        type: 'credit',
        description: 'Wallet recharge',
      });

      Alert.alert(
        'Payment Required',
        `Complete payment of ₹${amount} to add money to wallet. (Test mode - payment gateway integration pending)`,
        [
          {
            text: 'OK',
            onPress: () => {
              setAddAmount('');
              fetchWalletData();
            },
          },
        ]
      );
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to add money');
    } finally {
      setAddingMoney(false);
    }
  };

  const renderTransaction = ({ item }: any) => (
    <View style={styles.txnCard}>
      <View style={styles.txnIcon}>
        <Ionicons
          name={item.type === 'credit' ? 'arrow-down-circle' : 'arrow-up-circle'}
          size={32}
          color={item.type === 'credit' ? '#10b981' : '#ef4444'}
        />
      </View>
      <View style={styles.txnInfo}>
        <Text style={styles.txnDescription}>{item.description}</Text>
        <Text style={styles.txnDate}>
          {new Date(item.createdAt).toLocaleDateString()}
        </Text>
      </View>
      <Text
        style={[
          styles.txnAmount,
          item.type === 'credit' ? styles.creditAmount : styles.debitAmount,
        ]}
      >
        {item.type === 'credit' ? '+' : '-'}₹{item.amount.toFixed(2)}
      </Text>
    </View>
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
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color="#ffffff" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>{i18n.t('wallet')}</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView
        contentContainerStyle={styles.scrollContent}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              fetchWalletData();
            }}
            tintColor="#10b981"
          />
        }
      >
        <View style={styles.balanceCard}>
          <Text style={styles.balanceLabel}>{i18n.t('walletBalance')}</Text>
          <Text style={styles.balanceAmount}>₹{balance.toFixed(2)}</Text>
          <View style={styles.balanceGradient} />
        </View>

        <View style={styles.addMoneySection}>
          <Text style={styles.sectionTitle}>{i18n.t('addMoney')}</Text>
          <View style={styles.addMoneyForm}>
            <TextInput
              style={styles.amountInput}
              placeholder="Enter amount"
              placeholderTextColor="#64748b"
              value={addAmount}
              onChangeText={setAddAmount}
              keyboardType="numeric"
            />
            <TouchableOpacity
              style={[styles.addButton, addingMoney && styles.addButtonDisabled]}
              onPress={handleAddMoney}
              disabled={addingMoney}
            >
              {addingMoney ? (
                <ActivityIndicator color="#ffffff" />
              ) : (
                <Text style={styles.addButtonText}>Add Money</Text>
              )}
            </TouchableOpacity>
          </View>
          <View style={styles.quickAmounts}>
            {[100, 500, 1000, 2000].map((amt) => (
              <TouchableOpacity
                key={amt}
                style={styles.quickAmountBtn}
                onPress={() => setAddAmount(amt.toString())}
              >
                <Text style={styles.quickAmountText}>₹{amt}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        <View style={styles.transactionsSection}>
          <Text style={styles.sectionTitle}>{i18n.t('transactions')}</Text>
          {transactions.length === 0 ? (
            <View style={styles.emptyContainer}>
              <Ionicons name="receipt-outline" size={64} color="#64748b" />
              <Text style={styles.emptyText}>No transactions yet</Text>
            </View>
          ) : (
            transactions.map((txn: any) => (
              <View key={txn._id}>{renderTransaction({ item: txn })}</View>
            ))
          )}
        </View>
      </ScrollView>

      <View style={styles.bottomNav}>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/customer/browse')}>
          <Ionicons name="football-outline" size={24} color="#64748b" />
          <Text style={styles.navText}>Browse</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navItem} onPress={() => router.replace('/customer/wallet')}>
          <Ionicons name="wallet" size={24} color="#10b981" />
          <Text style={styles.navTextActive}>Wallet</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.navItem} onPress={() => router.push('/customer/bookings')}>
          <Ionicons name="calendar-outline" size={24} color="#64748b" />
          <Text style={styles.navText}>Bookings</Text>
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
    padding: 16,
    paddingBottom: 100,
  },
  balanceCard: {
    backgroundColor: '#10b981',
    borderRadius: 20,
    padding: 32,
    marginBottom: 24,
    position: 'relative',
    overflow: 'hidden',
  },
  balanceGradient: {
    position: 'absolute',
    top: 0,
    right: 0,
    width: 200,
    height: 200,
    borderRadius: 100,
    backgroundColor: '#059669',
    opacity: 0.3,
  },
  balanceLabel: {
    fontSize: 14,
    color: '#ffffff',
    opacity: 0.9,
    marginBottom: 8,
  },
  balanceAmount: {
    fontSize: 42,
    fontWeight: 'bold',
    color: '#ffffff',
  },
  addMoneySection: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 16,
  },
  addMoneyForm: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 16,
  },
  amountInput: {
    flex: 1,
    backgroundColor: '#1e293b',
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    color: '#ffffff',
    fontSize: 16,
    borderWidth: 1,
    borderColor: '#334155',
  },
  addButton: {
    backgroundColor: '#10b981',
    paddingHorizontal: 24,
    borderRadius: 12,
    justifyContent: 'center',
  },
  addButtonDisabled: {
    opacity: 0.6,
  },
  addButtonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
  },
  quickAmounts: {
    flexDirection: 'row',
    gap: 8,
  },
  quickAmountBtn: {
    flex: 1,
    backgroundColor: '#1e293b',
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#334155',
  },
  quickAmountText: {
    color: '#10b981',
    fontSize: 14,
    fontWeight: '600',
  },
  transactionsSection: {
    marginBottom: 24,
  },
  txnCard: {
    flexDirection: 'row',
    backgroundColor: '#1e293b',
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    alignItems: 'center',
  },
  txnIcon: {
    marginRight: 12,
  },
  txnInfo: {
    flex: 1,
  },
  txnDescription: {
    fontSize: 16,
    color: '#ffffff',
    marginBottom: 4,
  },
  txnDate: {
    fontSize: 12,
    color: '#94a3b8',
  },
  txnAmount: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  creditAmount: {
    color: '#10b981',
  },
  debitAmount: {
    color: '#ef4444',
  },
  emptyContainer: {
    alignItems: 'center',
    marginTop: 40,
  },
  emptyText: {
    fontSize: 16,
    color: '#94a3b8',
    marginTop: 16,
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