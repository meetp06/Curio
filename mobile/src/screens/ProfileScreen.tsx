import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { colors, font, type } from '../theme';
import { Icon, PaperCard, StageTag, TopBar } from '../ui';
import { me, profileMenu } from '../mock';

export default function ProfileScreen({ onOpen }: { onOpen: (key: string) => void }) {
  return (
    <View style={styles.root}>
      <TopBar />
      <ScrollView contentContainerStyle={styles.content}>
        <PaperCard style={styles.card}>
          <StageTag />
          <View style={styles.avatarWrap}>
            <View style={styles.avatar}>
              <Icon name="account-circle" size={72} color={colors.crimson} />
            </View>
          </View>
          <Text style={styles.name}>{me.name}</Text>
          <Text style={styles.title}>{me.title}</Text>
          <View style={styles.badges}>
            <View style={styles.badge}>
              <Icon name="medal-outline" size={16} color={colors.indigo} />
              <Text style={styles.badgeText}>Level {me.level}</Text>
            </View>
            <View style={styles.badge}>
              <Icon name="fire" size={16} color={colors.crimson} />
              <Text style={styles.badgeText}>{me.streak} day streak</Text>
            </View>
            <View style={styles.badge}>
              <Icon name="star-four-points-outline" size={16} color={colors.inkSoft} />
              <Text style={styles.badgeText}>{me.xp.toLocaleString()} XP</Text>
            </View>
          </View>
        </PaperCard>

        <View style={styles.menu}>
          {profileMenu.map((m) => (
            <Pressable key={m.key} onPress={() => onOpen(m.key)}>
              <PaperCard soft style={styles.row}>
                <Icon name={m.icon} size={22} color={colors.ink} />
                <Text style={styles.rowText}>{m.label}</Text>
                <Icon name="chevron-right" size={22} color={colors.inkFaint} />
              </PaperCard>
            </Pressable>
          ))}
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 20, paddingBottom: 40, gap: 14 },
  card: { backgroundColor: colors.paper, alignItems: 'center' },
  avatarWrap: { marginTop: 6 },
  avatar: {
    width: 96, height: 96, borderRadius: 48, backgroundColor: colors.surface,
    alignItems: 'center', justifyContent: 'center',
    borderWidth: 1, borderColor: colors.line,
  },
  name: { ...type.headlineMd, color: colors.ink, marginTop: 12 },
  title: { ...type.bodyMd, color: colors.inkSoft },
  badges: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 14, justifyContent: 'center' },
  badge: {
    flexDirection: 'row', alignItems: 'center', gap: 6,
    backgroundColor: colors.white, borderRadius: 4, paddingVertical: 6, paddingHorizontal: 10,
    borderWidth: 1, borderColor: colors.line,
  },
  badgeText: { fontFamily: font.semi, fontSize: 13, color: colors.ink },
  menu: { gap: 10 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  rowText: { ...type.bodyLg, color: colors.ink, flex: 1 },
});
