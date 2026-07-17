import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { colors, font, type } from '../theme';
import { Icon, PaperCard, SectionLabel, StageTag, TopBar } from '../ui';
import { activity } from '../mock';

export default function CommunityScreen() {
  return (
    <View style={styles.root}>
      <TopBar xp={1240} />
      <ScrollView contentContainerStyle={styles.content}>
        <View>
          <SectionLabel>Global Dojo Activity</SectionLabel>
          <Text style={styles.sub}>Scholar deeds from across the fold.</Text>
        </View>
        <StageTag />

        {activity.map((a) => (
          <PaperCard key={a.id} soft style={styles.item}>
            <View style={styles.iconWrap}>
              <Icon name={a.icon} size={22} color={colors.crimson} />
            </View>
            <View style={styles.body}>
              <Text style={styles.line}>
                <Text style={styles.who}>{a.who}</Text> {a.did}
              </Text>
              <View style={styles.meta}>
                <Icon name="map-marker-outline" size={13} color={colors.inkFaint} />
                <Text style={styles.metaText}>{a.where}</Text>
                <Icon name="clock-outline" size={13} color={colors.inkFaint} />
                <Text style={styles.metaText}>{a.when}</Text>
              </View>
            </View>
          </PaperCard>
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 20, paddingBottom: 40, gap: 12 },
  sub: { ...type.bodyMd, color: colors.inkSoft, marginTop: -4 },
  item: { flexDirection: 'row', gap: 14, alignItems: 'center' },
  iconWrap: {
    width: 44, height: 44, borderRadius: 22, backgroundColor: colors.badBg,
    alignItems: 'center', justifyContent: 'center',
  },
  body: { flex: 1, gap: 4 },
  line: { ...type.bodyMd, color: colors.ink },
  who: { fontFamily: font.bold },
  meta: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  metaText: { ...type.label, color: colors.inkFaint, marginRight: 6 },
});
