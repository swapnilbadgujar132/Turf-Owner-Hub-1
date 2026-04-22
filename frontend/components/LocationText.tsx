import React from 'react';
import { Text, StyleSheet, View, TextStyle, StyleProp } from 'react-native';
import { Ionicons } from '@expo/vector-icons';

type LocationLike =
  | string
  | {
      address?: string;
      city?: string;
      state?: string;
      pincode?: string;
      latitude?: number;
      longitude?: number;
    }
  | null
  | undefined;

interface Props {
  location: LocationLike;
  style?: StyleProp<TextStyle>;
  iconColor?: string;
  iconSize?: number;
  showIcon?: boolean;
  numberOfLines?: number;
  detailed?: boolean; // show full address if true
  fallback?: string;
}

/**
 * Safely renders a location that may be a plain string or a structured
 * `{ address, city, state, pincode }` object. Prevents the
 * "Objects are not valid as a React child" crash when the backend
 * switches schema shapes.
 */
export function formatLocation(location: LocationLike, detailed = false, fallback = 'Location not specified'): string {
  if (!location) return fallback;
  if (typeof location === 'string') return location.trim() || fallback;
  if (typeof location === 'object') {
    if (detailed) {
      const parts = [location.address, location.city, location.state, location.pincode]
        .filter((p) => p && String(p).trim().length > 0);
      return parts.length ? parts.join(', ') : fallback;
    }
    return (
      (location.city && String(location.city).trim()) ||
      (location.address && String(location.address).trim()) ||
      (location.state && String(location.state).trim()) ||
      fallback
    );
  }
  return fallback;
}

const LocationText: React.FC<Props> = ({
  location,
  style,
  iconColor = '#64748b',
  iconSize = 14,
  showIcon = true,
  numberOfLines = 1,
  detailed = false,
  fallback = 'Location not specified',
}) => {
  const text = formatLocation(location, detailed, fallback);
  return (
    <View style={styles.row}>
      {showIcon ? (
        <Ionicons name="location" size={iconSize} color={iconColor} style={styles.icon} />
      ) : null}
      <Text style={[styles.text, style]} numberOfLines={numberOfLines}>
        {text}
      </Text>
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  icon: {
    marginRight: 4,
  },
  text: {
    flex: 1,
    color: '#94a3b8',
    fontSize: 14,
  },
});

export default LocationText;
