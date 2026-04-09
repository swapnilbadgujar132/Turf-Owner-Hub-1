import { I18n } from 'i18n-js';
import * as Localization from 'expo-localization';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { translations } from './translations';

const i18n = new I18n(translations);

// Set the locale once at the beginning of your app
i18n.locale = Localization.locale;

// When a value is missing from a language it'll fallback to another language with the key present
i18n.enableFallback = true;
i18n.defaultLocale = 'en';

export const setLanguage = async (lang) => {
  i18n.locale = lang;
  await AsyncStorage.setItem('userLanguage', lang);
};

export const getStoredLanguage = async () => {
  const stored = await AsyncStorage.getItem('userLanguage');
  if (stored) {
    i18n.locale = stored;
    return stored;
  }
  return 'en';
};

export default i18n;
