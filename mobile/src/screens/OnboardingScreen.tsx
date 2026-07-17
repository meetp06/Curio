import { StyleSheet, Text, View } from 'react-native';
import { colors, type } from '../theme';
import { CrimsonButton, Icon } from '../ui';

export default function OnboardingScreen({ onBegin }: { onBegin: () => void }) {
  return (
    <View style={styles.root}>
      <View style={styles.top}>
        <View style={styles.crest}>
          <Icon name="fire" size={44} color={colors.crimson} />
        </View>
        <Text style={styles.title}>Forge Your Mind</Text>
        <Text style={styles.blurb}>
          Step onto the path of the scholar-warrior. Curio turns any topic into a ladder of
          questions you climb until you miss.
        </Text>
        <View style={styles.social}>
          <Icon name="account-group" size={18} color={colors.inkSoft} />
          <Text style={styles.socialText}>Join 5M+ scholars</Text>
        </View>
      </View>

      <View style={styles.bottom}>
        <CrimsonButton label="Begin Your Journey" icon="arrow-right" onPress={onBegin} />
        <Text onPress={onBegin} style={styles.guest}>Continue as guest</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.paper, padding: 28, justifyContent: 'space-between' },
  top: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 16 },
  crest: {
    width: 88, height: 88, borderRadius: 44, backgroundColor: colors.surface,
    alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: colors.line,
  },
  title: { ...type.displayLg, fontSize: 40, color: colors.ink, textAlign: 'center' },
  blurb: { ...type.bodyLg, color: colors.inkSoft, textAlign: 'center', maxWidth: 320 },
  social: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 8 },
  socialText: { ...type.label, color: colors.inkSoft },
  bottom: { gap: 14, paddingBottom: 20, alignItems: 'stretch' },
  guest: { ...type.bodyMd, color: colors.inkSoft, textDecorationLine: 'underline', textAlign: 'center' },
});
