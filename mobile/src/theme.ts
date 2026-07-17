// Bushido Paper — the visual identity from the Stitch design system
// (stitch_curio_generative_learning_game/bushido_paper/DESIGN.md), adapted to
// React Native. Warm papercraft ground, crimson brush accent, indigo secondary.
export const colors = {
  // grounds
  bg: '#fff8f6', // paper surface
  paper: '#f4f1e8', // washi canvas / primary-container
  surface: '#ffe9e3', // surface-container
  surfaceHigh: '#ffe2da',
  surfaceVariant: '#ffdbd0',
  white: '#ffffff',

  // ink
  ink: '#2c160e', // on-surface
  inkSoft: '#474740', // on-surface-variant
  inkFaint: '#78776f', // outline
  line: '#c9c6bd', // outline-variant

  // accents
  crimson: '#ba1a20', // tertiary — the brush / primary action
  crimsonInk: '#ffffff',
  indigo: '#4c56af', // secondary — links, level accents
  indigoContainer: '#e0e0ff',

  // reveal semantics (the palette has none — chosen to sit on cream)
  good: '#3f7a54', // correct — muted forest, reads on paper
  goodBg: '#e4efe6',
  bad: '#ba1a20', // wrong — reuse the crimson
  badBg: '#ffe2da',

  // papercraft shadow tint
  shadow: '#5d4037',
};

export const font = {
  // Bricolage Grotesque, loaded in App.tsx via @expo-google-fonts.
  // These strings must match the export names passed to useFonts().
  display: 'BricolageGrotesque_800ExtraBold',
  bold: 'BricolageGrotesque_700Bold',
  semi: 'BricolageGrotesque_600SemiBold',
  body: 'BricolageGrotesque_400Regular',
};

export const type = {
  displayLg: { fontFamily: font.display, fontSize: 36, lineHeight: 42, letterSpacing: -0.7 },
  headlineMd: { fontFamily: font.bold, fontSize: 24, lineHeight: 32 },
  headlineSm: { fontFamily: font.bold, fontSize: 20, lineHeight: 28 },
  bodyLg: { fontFamily: font.body, fontSize: 18, lineHeight: 28 },
  bodyMd: { fontFamily: font.body, fontSize: 16, lineHeight: 24 },
  label: { fontFamily: font.semi, fontSize: 13, lineHeight: 18, letterSpacing: 0.6 },
};

// Papercraft raised-layer shadow (approximates the .paper-layer-2 box-shadow).
export const paperShadow = {
  shadowColor: colors.shadow,
  shadowOffset: { width: 3, height: 4 },
  shadowOpacity: 0.2,
  shadowRadius: 10,
  elevation: 5,
};

export const paperShadowSoft = {
  shadowColor: colors.shadow,
  shadowOffset: { width: 2, height: 2 },
  shadowOpacity: 0.14,
  shadowRadius: 4,
  elevation: 2,
};
