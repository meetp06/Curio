import { StyleSheet, Text, View } from 'react-native';
import { colors, font, type } from '../theme';
import { CrimsonButton, Icon, PaperCard } from '../ui';

export default function AchievementScreen({ onClose }: { onClose: () => void }) {
  return (
    <View style={styles.root}>
      <Text style={styles.kicker}>ACHIEVEMENT UNLOCKED</Text>

      <View style={styles.medal}>
        <Icon name="star-circle" size={110} color={colors.crimson} />
      </View>

      <Text style={styles.title}>Way of the Master</Text>

      <PaperCard style={styles.reward}>
        <View style={styles.rewardRow}>
          <Icon name="star-four-points" size={20} color={colors.crimson} />
          <Text style={styles.rewardText}>Reward</Text>
          <Text style={styles.rewardXp}>+500 XP</Text>
        </View>
        <View style={styles.divider} />
        <View style={styles.rewardRow}>
          <Icon name="account-circle" size={20} color={colors.indigo} />
          <Text style={styles.rewardText}>New Avatar</Text>
          <Text style={styles.rewardAvatar}>Paper Samurai</Text>
        </View>
      </PaperCard>

      <View style={{ height: 10 }} />
      <CrimsonButton label="Share to Path" icon="share-variant" onPress={onClose} />
      <Text onPress={onClose} style={styles.return}>Return to Dojo</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.paper, alignItems: 'center', justifyContent: 'center', padding: 28, gap: 14 },
  kicker: { ...type.label, color: colors.crimson, letterSpacing: 2, fontSize: 13 },
  medal: {
    width: 150, height: 150, borderRadius: 75, backgroundColor: colors.surface,
    alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: colors.line,
  },
  title: { ...type.displayLg, color: colors.ink, textAlign: 'center' },
  reward: { width: '100%', gap: 12 },
  rewardRow: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  rewardText: { ...type.bodyLg, color: colors.inkSoft, flex: 1 },
  rewardXp: { fontFamily: font.bold, fontSize: 18, color: colors.crimson },
  rewardAvatar: { fontFamily: font.bold, fontSize: 15, color: colors.indigo },
  divider: { height: 1, backgroundColor: colors.line },
  return: { ...type.bodyMd, color: colors.inkSoft, textDecorationLine: 'underline', marginTop: 4 },
});
