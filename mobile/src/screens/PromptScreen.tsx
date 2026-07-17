import { useState } from 'react';
import {
  ActivityIndicator,
  Keyboard,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { startRun, type PublicRung } from '../api';
import { colors, paperShadow, paperShadowSoft, type } from '../theme';

const SPARKS = ['DCF modeling', 'Options greeks', 'CAP theorem', 'Organic chemistry'];

type Props = {
  onStarted: (runId: string, rung: PublicRung) => void;
};

export default function PromptScreen({ onStarted }: Props) {
  const [topic, setTopic] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function climb() {
    const t = topic.trim();
    if (!t || busy) return;
    Keyboard.dismiss();
    setBusy(true);
    setError(null);
    try {
      const { run_id, rung } = await startRun(t);
      onStarted(run_id, rung);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Try again.');
      setBusy(false);
    }
  }

  return (
    <ScrollView
      style={styles.root}
      contentContainerStyle={styles.content}
      keyboardShouldPersistTaps="handled"
    >
      <View style={styles.brand}>
        <Text style={styles.fire}>🔥</Text>
        <Text style={styles.wordmark}>Curio</Text>
      </View>

      <Text style={styles.h1}>What do you want to master today?</Text>
      <Text style={styles.lede}>
        Name a topic. Curio builds a ladder of questions that get harder each rung —
        climb until you miss.
      </Text>

      {/* Washi paper canvas */}
      <View style={[styles.canvas, paperShadow]}>
        <TextInput
          style={styles.input}
          placeholder="Describe a topic, concept, or exam…"
          placeholderTextColor={colors.inkFaint}
          value={topic}
          onChangeText={setTopic}
          multiline
          autoFocus
          editable={!busy}
        />
      </View>

      <Text style={styles.sparkLabel}>💡 Sparks</Text>
      <View style={styles.sparks}>
        {SPARKS.map((s) => (
          <Pressable
            key={s}
            onPress={() => setTopic(s)}
            disabled={busy}
            style={[styles.chip, paperShadowSoft]}
          >
            <Text style={styles.chipText}>{s}</Text>
          </Pressable>
        ))}
      </View>

      {error && <Text style={styles.error}>{error}</Text>}

      <Pressable
        onPress={climb}
        disabled={busy || !topic.trim()}
        style={[
          styles.cta,
          paperShadow,
          (busy || !topic.trim()) && styles.ctaDisabled,
        ]}
      >
        {busy ? (
          <View style={styles.ctaBusy}>
            <ActivityIndicator color={colors.crimsonInk} />
            <Text style={styles.ctaText}>Building your ladder…</Text>
          </View>
        ) : (
          <Text style={styles.ctaText}>Climb ✦</Text>
        )}
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 24, paddingTop: 72, paddingBottom: 48 },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 28 },
  fire: { fontSize: 20 },
  wordmark: { ...type.headlineMd, color: colors.crimson },
  h1: { ...type.displayLg, color: colors.ink },
  lede: { ...type.bodyMd, color: colors.inkSoft, marginTop: 12 },
  canvas: {
    backgroundColor: colors.bg,
    borderWidth: 1,
    borderColor: 'rgba(93,64,55,0.18)',
    borderRadius: 4,
    marginTop: 24,
    minHeight: 200,
    padding: 20,
  },
  input: { ...type.bodyLg, color: colors.ink, flex: 1, textAlignVertical: 'top', minHeight: 160 },
  sparkLabel: { ...type.label, color: colors.inkSoft, marginTop: 22, marginBottom: 10, textTransform: 'uppercase' },
  sparks: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: {
    backgroundColor: colors.surfaceVariant,
    borderRadius: 4,
    paddingVertical: 7,
    paddingHorizontal: 14,
  },
  chipText: { ...type.label, color: colors.ink },
  error: { ...type.bodyMd, color: colors.crimson, marginTop: 18 },
  cta: {
    backgroundColor: colors.crimson,
    borderRadius: 4,
    paddingVertical: 16,
    alignItems: 'center',
    marginTop: 26,
  },
  ctaDisabled: { opacity: 0.4 },
  ctaBusy: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  ctaText: { ...type.headlineSm, color: colors.crimsonInk },
});
