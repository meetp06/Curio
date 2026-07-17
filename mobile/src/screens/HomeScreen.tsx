import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { colors, type } from '../theme';
import { CrimsonButton, Icon, PaperCard, SectionLabel, StageTag, TopBar } from '../ui';
import { me, scrolls } from '../mock';

export default function HomeScreen({ onBegin }: { onBegin: () => void }) {
  return (
    <View style={styles.root}>
      <TopBar xp={me.xp} />
      <ScrollView contentContainerStyle={styles.content}>
        {/* Hero — the Bushido Path */}
        <PaperCard style={styles.hero}>
          <StageTag />
          <Text style={styles.kicker}>BUSHIDO PATH</Text>
          <Text style={styles.heroTitle}>Master the Bow</Text>
          <Text style={styles.heroBlurb}>
            Focus your mind. Draw your string. Curio turns any topic into a ladder you climb.
          </Text>
          <View style={{ height: 14 }} />
          <CrimsonButton label="Begin a climb" icon="arrow-right" onPress={onBegin} />
        </PaperCard>

        <View style={styles.streak}>
          <Icon name="fire" size={22} color={colors.crimson} />
          <Text style={styles.streakText}>{me.streak} Day Streak</Text>
        </View>

        <SectionLabel>Today's Scrolls</SectionLabel>
        {scrolls.map((s) => (
          <PaperCard key={s.id} soft style={styles.scroll}>
            <View style={styles.scrollHead}>
              <Icon name="book-open-variant" size={20} color={colors.indigo} />
              {s.featured && <Text style={styles.featured}>FEATURED</Text>}
            </View>
            <Text style={styles.scrollTitle}>{s.title}</Text>
            <Text style={styles.scrollBlurb}>{s.blurb}</Text>
            <Text style={styles.scrollMeta}>Est. {s.read} read</Text>
          </PaperCard>
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 20, paddingBottom: 40, gap: 14 },
  hero: { backgroundColor: colors.paper, gap: 6 },
  kicker: { ...type.label, color: colors.crimson, letterSpacing: 1.5, marginTop: 10 },
  heroTitle: { ...type.displayLg, fontSize: 30, color: colors.ink },
  heroBlurb: { ...type.bodyMd, color: colors.inkSoft, marginTop: 4 },
  streak: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 4 },
  streakText: { ...type.headlineSm, color: colors.ink },
  scroll: { gap: 4 },
  scrollHead: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  featured: { ...type.label, color: colors.crimson, fontSize: 11 },
  scrollTitle: { ...type.headlineSm, color: colors.ink, marginTop: 4 },
  scrollBlurb: { ...type.bodyMd, color: colors.inkSoft },
  scrollMeta: { ...type.label, color: colors.inkFaint, marginTop: 6 },
});
