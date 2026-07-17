import { StatusBar } from 'expo-status-bar';
import { useState } from 'react';
import { ActivityIndicator, View } from 'react-native';
import {
  BricolageGrotesque_400Regular,
  BricolageGrotesque_600SemiBold,
  BricolageGrotesque_700Bold,
  BricolageGrotesque_800ExtraBold,
  useFonts,
} from '@expo-google-fonts/bricolage-grotesque';
import type { PublicRung } from './src/api';
import { colors } from './src/theme';
import PromptScreen from './src/screens/PromptScreen';
import PlayScreen from './src/screens/PlayScreen';
import ResultScreen from './src/screens/ResultScreen';

const TIER_COUNT = 15; // matches backend curio/config.py

type Screen =
  | { name: 'prompt' }
  | { name: 'play'; runId: string; firstRung: PublicRung }
  | { name: 'result'; runId: string };

export default function App() {
  const [fontsLoaded] = useFonts({
    BricolageGrotesque_400Regular,
    BricolageGrotesque_600SemiBold,
    BricolageGrotesque_700Bold,
    BricolageGrotesque_800ExtraBold,
  });
  const [screen, setScreen] = useState<Screen>({ name: 'prompt' });

  if (!fontsLoaded) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.bg, alignItems: 'center', justifyContent: 'center' }}>
        <ActivityIndicator color={colors.crimson} size="large" />
      </View>
    );
  }

  return (
    <>
      <StatusBar style="dark" />
      {screen.name === 'prompt' && (
        <PromptScreen
          onStarted={(runId, firstRung) => setScreen({ name: 'play', runId, firstRung })}
        />
      )}
      {screen.name === 'play' && (
        <PlayScreen
          runId={screen.runId}
          firstRung={screen.firstRung}
          tierCount={TIER_COUNT}
          onFinished={() => setScreen({ name: 'result', runId: screen.runId })}
        />
      )}
      {screen.name === 'result' && (
        <ResultScreen runId={screen.runId} onRestart={() => setScreen({ name: 'prompt' })} />
      )}
    </>
  );
}
