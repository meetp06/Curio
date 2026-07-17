// Mock content for the Stage 2 screens (dashboard, duels, leaderboard,
// community, profile, etc). None of this is wired to a backend yet — it's
// faithful placeholder data so the screens render as designed. When Stage 2
// ships (accounts, XP, duels, social), these get replaced by real API data.

export const me = {
  name: 'Ryu Hayabusa',
  rank: 'Initiate Scholar',
  title: 'Master of the Digital Fold',
  level: 12,
  xp: 1250,
  streak: 12,
};

export const scrolls = [
  { id: '1', title: "The Crane's Flight", blurb: 'Patience and precision in traditional paper folding.', read: '5 min', featured: true },
  { id: '2', title: 'Sumi-e Mastery', blurb: 'The discipline of the single ink stroke.', read: '7 min', featured: false },
  { id: '3', title: 'The Discipline of Value', blurb: 'Premium, strike price, and the space between.', read: '6 min', featured: false },
];

export const leaderboard = [
  { rank: 1, name: 'Miyamoto M.', tier: 'Grandmaster', xp: 14200 },
  { rank: 2, name: 'Tomoe G.', tier: 'Master', xp: 13850 },
  { rank: 3, name: 'Hanzo H.', tier: 'Adept', xp: 12440 },
  { rank: 4, name: 'Elena K.', tier: 'Adept', xp: 11020 },
  { rank: 5, name: 'Ryu Hayabusa', tier: 'Initiate', xp: 1250 },
];

export const activity = [
  { id: '1', who: 'Miyamoto M.', did: 'mastered Zen Architecture', where: 'Kyoto, JP', when: '2 mins ago', icon: 'school' as const },
  { id: '2', who: 'Elena K.', did: 'claimed the Iron Brush reward', where: 'Berlin, DE', when: '8 mins ago', icon: 'sword-cross' as const },
  { id: '3', who: 'Tomoe G.', did: 'reached a 30-day streak', where: 'Osaka, JP', when: '21 mins ago', icon: 'fire' as const },
];

export const duel = {
  you: { name: 'You', score: 2 },
  rival: { name: 'Rival_Ninja', score: 0 },
  round: 3,
  rounds: 5,
  question: 'Which period followed the Kamakura shogunate?',
  options: ['Heian Period', 'Muromachi Period', 'Edo Period', 'Meiji Restoration'],
  correct: 1,
  seconds: 12,
};

export const profileMenu = [
  { key: 'journey', label: 'My Journey', icon: 'book-open-page-variant' as const },
  { key: 'techniques', label: 'Techniques', icon: 'sword' as const },
  { key: 'history', label: 'History', icon: 'history' as const },
  { key: 'code', label: 'Bushido Code', icon: 'shield-outline' as const },
  { key: 'settings', label: 'Settings', icon: 'cog-outline' as const },
];

export const textures = ['Gold Foil', 'Indigo Weave', 'Washi'];
