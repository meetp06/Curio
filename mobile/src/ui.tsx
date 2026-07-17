import { MaterialCommunityIcons } from '@expo/vector-icons';
import type { ReactNode } from 'react';
import { Pressable, StyleSheet, Text, View, type StyleProp, type ViewStyle } from 'react-native';
import { colors, font, paperShadow, paperShadowSoft, type } from './theme';

type IconName = keyof typeof MaterialCommunityIcons.glyphMap;

export function Icon({ name, size = 22, color = colors.ink }: { name: IconName; size?: number; color?: string }) {
  return <MaterialCommunityIcons name={name} size={size} color={color} />;
}

/** Raised washi paper card — the core surface of every screen. */
export function PaperCard({ children, style, soft }: { children: ReactNode; style?: StyleProp<ViewStyle>; soft?: boolean }) {
  return <View style={[styles.card, soft ? paperShadowSoft : paperShadow, style]}>{children}</View>;
}

export function Chip({ label, active, onPress }: { label: string; active?: boolean; onPress?: () => void }) {
  return (
    <Pressable onPress={onPress} style={[styles.chip, paperShadowSoft, active && styles.chipActive]}>
      <Text style={[styles.chipText, active && styles.chipTextActive]}>{label}</Text>
    </Pressable>
  );
}

/** Small honest marker on screens with no backend yet. */
export function StageTag({ label = 'Stage 2 preview' }: { label?: string }) {
  return (
    <View style={styles.stageTag}>
      <Icon name="progress-clock" size={12} color={colors.inkSoft} />
      <Text style={styles.stageTagText}>{label}</Text>
    </View>
  );
}

/** Top app bar with the wordmark + optional XP pill. */
export function TopBar({ title = 'Curio', xp, right }: { title?: string; xp?: number; right?: ReactNode }) {
  return (
    <View style={styles.topbar}>
      <View style={styles.brandRow}>
        <Icon name="fire" size={20} color={colors.crimson} />
        <Text style={styles.wordmark}>{title}</Text>
      </View>
      {right ??
        (xp !== undefined ? (
          <View style={[styles.xpPill, paperShadowSoft]}>
            <Text style={styles.xpText}>{xp.toLocaleString()} XP</Text>
          </View>
        ) : null)}
    </View>
  );
}

export function SectionLabel({ children }: { children: ReactNode }) {
  return <Text style={styles.sectionLabel}>{children}</Text>;
}

/** Primary crimson origami button. */
export function CrimsonButton({ label, onPress, icon }: { label: string; onPress?: () => void; icon?: IconName }) {
  return (
    <Pressable onPress={onPress} style={[styles.btn, paperShadow]}>
      <Text style={styles.btnText}>{label}</Text>
      {icon && <Icon name={icon} size={18} color={colors.crimsonInk} />}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.white,
    borderRadius: 4,
    borderWidth: 1,
    borderColor: 'rgba(93,64,55,0.12)',
    padding: 18,
  },
  chip: {
    backgroundColor: colors.surfaceVariant,
    borderRadius: 4,
    paddingVertical: 7,
    paddingHorizontal: 14,
  },
  chipActive: { backgroundColor: colors.crimson },
  chipText: { ...type.label, color: colors.ink },
  chipTextActive: { color: colors.crimsonInk },
  stageTag: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    alignSelf: 'flex-start',
    backgroundColor: colors.surface,
    borderRadius: 999,
    paddingVertical: 4,
    paddingHorizontal: 10,
    borderWidth: 1,
    borderColor: colors.line,
  },
  stageTagText: { fontFamily: font.semi, fontSize: 11, color: colors.inkSoft, letterSpacing: 0.4 },
  topbar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingTop: 56,
    paddingBottom: 12,
    backgroundColor: colors.bg,
  },
  brandRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  wordmark: { ...type.headlineMd, color: colors.crimson },
  xpPill: {
    backgroundColor: colors.surfaceHigh,
    borderRadius: 4,
    paddingVertical: 5,
    paddingHorizontal: 12,
  },
  xpText: { ...type.label, color: colors.crimson },
  sectionLabel: {
    ...type.label,
    color: colors.inkSoft,
    textTransform: 'uppercase',
    marginBottom: 10,
  },
  btn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    backgroundColor: colors.crimson,
    borderRadius: 4,
    paddingVertical: 15,
    paddingHorizontal: 28,
  },
  btnText: { ...type.headlineSm, color: colors.crimsonInk },
});
