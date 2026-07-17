import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { colors, font, type } from '../theme';
import { Icon, PaperCard, StageTag, TopBar } from '../ui';
import { duel } from '../mock';

export default function DuelScreen() {
  return (
    <View style={styles.root}>
      <TopBar />
      <ScrollView contentContainerStyle={styles.content}>
        <StageTag label="Stage 2 preview · not live" />

        {/* Versus header */}
        <PaperCard style={styles.vs}>
          <View style={styles.side}>
            <View style={[styles.token, { backgroundColor: colors.indigoContainer }]}>
              <Icon name="account" size={30} color={colors.indigo} />
            </View>
            <Text style={styles.sideName}>{duel.you.name}</Text>
            <Text style={styles.score}>{duel.you.score}</Text>
          </View>
          <View style={styles.middle}>
            <Text style={styles.vsText}>VS</Text>
            <Text style={styles.round}>Round {duel.round}/{duel.rounds}</Text>
          </View>
          <View style={styles.side}>
            <View style={[styles.token, { backgroundColor: colors.badBg }]}>
              <Icon name="ninja" size={30} color={colors.crimson} />
            </View>
            <Text style={styles.sideName}>{duel.rival.name}</Text>
            <Text style={styles.score}>{duel.rival.score}</Text>
          </View>
        </PaperCard>

        {/* Timer */}
        <View style={styles.timerRow}>
          <Icon name="timer-sand" size={16} color={colors.inkSoft} />
          <Text style={styles.timerLabel}>Time Remaining</Text>
          <Text style={styles.timerVal}>0:{String(duel.seconds).padStart(2, '0')}</Text>
        </View>
        <View style={styles.timerTrack}><View style={styles.timerFill} /></View>

        {/* Question */}
        <PaperCard style={styles.q}>
          <Text style={styles.qText}>{duel.question}</Text>
        </PaperCard>
        <View style={styles.opts}>
          {duel.options.map((o, i) => (
            <PaperCard key={i} soft style={styles.opt}>
              <Text style={styles.optLetter}>{String.fromCharCode(65 + i)}</Text>
              <Text style={styles.optText}>{o}</Text>
            </PaperCard>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 20, paddingBottom: 40, gap: 14 },
  vs: { backgroundColor: colors.paper, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  side: { alignItems: 'center', gap: 6, width: 96 },
  token: { width: 56, height: 56, borderRadius: 28, alignItems: 'center', justifyContent: 'center' },
  sideName: { fontFamily: font.semi, fontSize: 13, color: colors.ink },
  score: { ...type.displayLg, fontSize: 34, color: colors.crimson },
  middle: { alignItems: 'center', gap: 4 },
  vsText: { ...type.displayLg, fontSize: 22, color: colors.inkFaint },
  round: { ...type.label, color: colors.inkSoft },
  timerRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  timerLabel: { ...type.label, color: colors.inkSoft, flex: 1 },
  timerVal: { fontFamily: font.bold, color: colors.crimson, fontSize: 15 },
  timerTrack: { height: 6, borderRadius: 6, backgroundColor: colors.line, overflow: 'hidden' },
  timerFill: { height: '100%', width: '55%', backgroundColor: colors.crimson },
  q: { backgroundColor: colors.white },
  qText: { ...type.headlineSm, color: colors.ink },
  opts: { gap: 10 },
  opt: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  optLetter: { fontFamily: font.bold, color: colors.crimson, fontSize: 15, width: 18 },
  optText: { ...type.bodyMd, color: colors.ink, flex: 1 },
});
