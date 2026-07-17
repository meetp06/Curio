import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Image,
  Pressable,
  Share,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { cardUrl, fetchResult, type RunResult } from '../api';
import { colors, paperShadow, type } from '../theme';

type Props = {
  runId: string;
  onRestart: () => void;
};

export default function ResultScreen({ runId, onRestart }: Props) {
  const [result, setResult] = useState<RunResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchResult(runId)
      .then(setResult)
      .catch((e) => setError(e instanceof Error ? e.message : 'Try again.'));
  }, [runId]);

  function standingLine(r: RunResult): string {
    // Never a fabricated percentile — matches the backend's honesty rule.
    if (r.standing.kind === 'percentile' && r.standing.value !== null) {
      return `Beat ${r.standing.value}% of climbers`;
    }
    return 'First climber on this topic';
  }

  async function share() {
    if (!result) return;
    await Share.share({
      message: `I got to Level ${result.depth} on "${result.topic}" in Curio. How deep can you go?`,
      url: cardUrl(runId), // iOS attaches the card image
    });
  }

  if (error) {
    return (
      <View style={styles.center}>
        <Text style={styles.err}>{error}</Text>
        <Pressable onPress={onRestart} style={[styles.cta, paperShadow]}>
          <Text style={styles.ctaText}>Back to start</Text>
        </Pressable>
      </View>
    );
  }

  if (!result) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={colors.crimson} size="large" />
      </View>
    );
  }

  return (
    <View style={styles.root}>
      {/* The server-rendered brain card — the share surface. */}
      <Image
        source={{ uri: cardUrl(runId) }}
        style={[styles.card, paperShadow]}
        resizeMode="contain"
      />

      <Text style={styles.summary}>
        You reached <Text style={styles.summaryStrong}>Level {result.depth}</Text> of{' '}
        {result.tier_count} on {result.topic}.
      </Text>
      <Text style={styles.standing}>{standingLine(result)}</Text>

      <Pressable onPress={share} style={[styles.cta, paperShadow]}>
        <Text style={styles.ctaText}>Share your card ✦</Text>
      </Pressable>
      <Pressable onPress={onRestart} style={styles.secondary}>
        <Text style={styles.secondaryText}>Climb your own topic</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: colors.bg, padding: 24, paddingTop: 64, alignItems: 'center' },
  center: { flex: 1, backgroundColor: colors.bg, alignItems: 'center', justifyContent: 'center', padding: 24, gap: 20 },
  card: {
    width: '86%',
    aspectRatio: 4 / 5,
    borderRadius: 8,
    backgroundColor: colors.surface,
  },
  summary: { ...type.bodyLg, color: colors.ink, textAlign: 'center', marginTop: 24 },
  summaryStrong: { fontFamily: type.headlineSm.fontFamily, color: colors.crimson },
  standing: { ...type.label, color: colors.inkSoft, marginTop: 6, textTransform: 'uppercase' },
  cta: {
    backgroundColor: colors.crimson,
    borderRadius: 4,
    paddingVertical: 15,
    paddingHorizontal: 40,
    alignItems: 'center',
    marginTop: 26,
  },
  ctaText: { ...type.headlineSm, color: colors.crimsonInk },
  secondary: { marginTop: 16, paddingVertical: 10 },
  secondaryText: { ...type.bodyMd, color: colors.inkSoft, textDecorationLine: 'underline' },
  err: { ...type.bodyLg, color: colors.crimson, textAlign: 'center' },
});
