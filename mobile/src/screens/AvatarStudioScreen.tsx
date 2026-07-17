import { useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { colors, font, type } from '../theme';
import { Chip, CrimsonButton, Icon, PaperCard, SectionLabel, StageTag, TopBar } from '../ui';
import { textures } from '../mock';

function Param({ label, value }: { label: string; value: string }) {
  return (
    <View style={styles.param}>
      <Text style={styles.paramLabel}>{label}</Text>
      <View style={styles.track}>
        <View style={styles.fill} />
      </View>
      <Text style={styles.paramValue}>{value}</Text>
    </View>
  );
}

export default function AvatarStudioScreen() {
  const [texture, setTexture] = useState(textures[0]);
  return (
    <View style={styles.root}>
      <TopBar title="Curio Studio" />
      <ScrollView contentContainerStyle={styles.content}>
        <StageTag />
        <PaperCard style={styles.preview}>
          <View style={styles.avatar}>
            <Icon name="face-man-shimmer" size={90} color={colors.crimson} />
          </View>
          <Text style={styles.previewName}>Paper Samurai</Text>
        </PaperCard>

        <SectionLabel>Texture</SectionLabel>
        <View style={styles.chips}>
          {textures.map((t) => (
            <Chip key={t} label={t} active={t === texture} onPress={() => setTexture(t)} />
          ))}
        </View>

        <SectionLabel>Avatar Parameters</SectionLabel>
        <PaperCard soft style={{ gap: 18 }}>
          <Param label="Fold Sharpness" value="85%" />
          <Param label="Paper Weight" value="240g" />
        </PaperCard>

        <View style={{ height: 8 }} />
        <CrimsonButton label="Seal Identity" icon="check" />
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 20, paddingBottom: 40, gap: 12 },
  preview: { backgroundColor: colors.paper, alignItems: 'center', gap: 10 },
  avatar: {
    width: 130, height: 130, borderRadius: 65, backgroundColor: colors.surface,
    alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderColor: colors.line,
  },
  previewName: { ...type.headlineSm, color: colors.ink },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  param: { gap: 6 },
  paramLabel: { fontFamily: font.semi, fontSize: 14, color: colors.ink },
  track: { height: 6, borderRadius: 6, backgroundColor: colors.line, overflow: 'hidden' },
  fill: { height: '100%', width: '70%', backgroundColor: colors.indigo },
  paramValue: { ...type.label, color: colors.inkFaint, alignSelf: 'flex-end' },
});
