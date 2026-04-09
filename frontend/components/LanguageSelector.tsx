import React, { useState, useEffect } from 'react';
import { View, Text, TouchableOpacity, StyleSheet, Modal } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import i18n, { setLanguage, getStoredLanguage } from '../i18n/i18n.config';

export default function LanguageSelector() {
  const [modalVisible, setModalVisible] = useState(false);
  const [currentLang, setCurrentLang] = useState('en');

  useEffect(() => {
    loadLanguage();
  }, []);

  const loadLanguage = async () => {
    const lang = await getStoredLanguage();
    setCurrentLang(lang);
  };

  const changeLanguage = async (lang: string) => {
    await setLanguage(lang);
    setCurrentLang(lang);
    setModalVisible(false);
  };

  return (
    <>
      <TouchableOpacity style={styles.button} onPress={() => setModalVisible(true)}>
        <Ionicons name="language" size={24} color="#10b981" />
        <Text style={styles.langText}>{currentLang.toUpperCase()}</Text>
      </TouchableOpacity>

      <Modal
        visible={modalVisible}
        transparent
        animationType="slide"
        onRequestClose={() => setModalVisible(false)}
      >
        <View style={styles.modalContainer}>
          <View style={styles.modalContent}>
            <Text style={styles.modalTitle}>Select Language</Text>
            
            <TouchableOpacity
              style={[styles.langOption, currentLang === 'en' && styles.langOptionActive]}
              onPress={() => changeLanguage('en')}
            >
              <Text style={[styles.langOptionText, currentLang === 'en' && styles.langOptionTextActive]}>
                🇬🇧 English
              </Text>
              {currentLang === 'en' && <Ionicons name="checkmark-circle" size={24} color="#10b981" />}
            </TouchableOpacity>

            <TouchableOpacity
              style={[styles.langOption, currentLang === 'hi' && styles.langOptionActive]}
              onPress={() => changeLanguage('hi')}
            >
              <Text style={[styles.langOptionText, currentLang === 'hi' && styles.langOptionTextActive]}>
                🇮🇳 हिंदी (Hindi)
              </Text>
              {currentLang === 'hi' && <Ionicons name="checkmark-circle" size={24} color="#10b981" />}
            </TouchableOpacity>

            <TouchableOpacity
              style={styles.closeButton}
              onPress={() => setModalVisible(false)}
            >
              <Text style={styles.closeButtonText}>Close</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    padding: 8,
  },
  langText: {
    color: '#10b981',
    fontSize: 14,
    fontWeight: '600',
  },
  modalContainer: {
    flex: 1,
    justifyContent: 'center',
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    padding: 24,
  },
  modalContent: {
    backgroundColor: '#1e293b',
    borderRadius: 16,
    padding: 24,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#ffffff',
    marginBottom: 20,
    textAlign: 'center',
  },
  langOption: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    backgroundColor: '#0f172a',
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 2,
    borderColor: '#334155',
  },
  langOptionActive: {
    borderColor: '#10b981',
    backgroundColor: '#10b98110',
  },
  langOptionText: {
    fontSize: 16,
    color: '#cbd5e1',
  },
  langOptionTextActive: {
    color: '#10b981',
    fontWeight: '600',
  },
  closeButton: {
    backgroundColor: '#334155',
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
    marginTop: 8,
  },
  closeButtonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
  },
});