import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { colors, font, type } from '../theme';
import { Icon, PaperCard, StageTag, TopBar } from '../ui';
import { leaderboard, me } from '../mock';

export default function LeaderboardScreen() {
  return (
    <View style={styles.root}>
      <TopBar />
      <ScrollView contentContainerStyle={styles.content}>
        <PaperCard style={styles.season}>
          <StageTag />
          <Text style={styles.seasonTitle}>Season of the Archer</Text>
          <View style={styles.seasonMeta}>
            <Icon name="clock-outline" size={15} color={colors.inkSoft} />
            <Text style={styles.seasonText}>Ends in 12 days</Text>
          </View>
        </PaperCard>

        {leaderboard.map((row) => {
          const isMe = row.name === me.name;
          return (
            <PaperCard key={row.rank} soft style={[styles.row, isMe && styles.rowMe]}>
              <Text style={[styles.rank, row.rank <= 3 && styles.rankTop]}>{row.rank}</Text>
              <View style={styles.who}>
                <Text style={[styles.name, isMe && styles.nameMe]}>{row.name}</Text>
                <Text style={styles.tier}>{row.tier}</Text>
              </View>
              <Text style={styles.xp}>{row.xp.toLocaleString()}</Text>
              <Text style={styles.xpUnit}>XP</Text>
            </PaperCard>
          );
        })}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 20, paddingBottom: 40, gap: 10 },
  season: { backgroundColor: colors.paper, marginBottom: 4 },
  seasonTitle: { ...type.headlineMd, color: colors.ink, marginTop: 8 },
  seasonMeta: { flexDirection: 'row', alignItems: 'center', gap: 6, marginTop: 4 },
  seasonText: { ...type.label, color: colors.inkSoft },
  row: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  rowMe: { backgroundColor: colors.badBg, borderColor: colors.crimson },
  rank: { fontFamily: font.bold, fontSize: 18, color: colors.inkFaint, width: 26, textAlign: 'center' },
  rankTop: { color: colors.crimson },
  who: { flex: 1 },
  name: { ...type.headlineSm, fontSize: 17, color: colors.ink },
  nameMe: { color: colors.crimson },
  tier: { ...type.label, color: colors.inkSoft },
  xp: { fontFamily: font.bold, fontSize: 17, color: colors.ink },
  xpUnit: { ...type.label, color: colors.inkFaint },
});
