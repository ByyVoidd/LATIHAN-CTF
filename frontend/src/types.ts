export interface User {
  id: number;
  username: string;
  display_name: string;
  created_at: string;
}

export interface CategoryMeta {
  key: string;
  label: string;
  description: string;
  order: number;
  id_prefix: string;
}

export interface DifficultyMeta {
  key: string;
  label: string;
  points: number;
  per_category: number;
  order: number;
}

export interface LimitsMeta {
  flag_max_length: number;
  username_min_length: number;
  username_max_length: number;
  password_min_length: number;
  page_size_default: number;
  page_size_max: number;
}

export interface Meta {
  app_name: string;
  categories: CategoryMeta[];
  difficulties: DifficultyMeta[];
  limits: LimitsMeta;
  max_points: number;
  registration_enabled: boolean;
}

export interface ChallengeSummary {
  id: string;
  name: string;
  category: string;
  difficulty: string;
  points: number;
  summary: string;
  solved: boolean;
  hint_count: number;
  file_count: number;
  has_lab: boolean;
  tags: string[];
}

export interface ChallengeListResponse {
  items: ChallengeSummary[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface ChallengeFile {
  id: number;
  display_name: string;
  content_type: string;
  size_bytes: number;
  sha256: string;
}

export interface UnlockedHint {
  id: number;
  sequence: number;
  text: string;
}

export interface NextHint {
  id: number;
  sequence: number;
}

export interface LabInfo {
  type: string;
  target: string;
}

export interface ChallengeDetail {
  id: string;
  name: string;
  category: string;
  difficulty: string;
  points: number;
  author: string;
  version: number;
  description: string;
  scenario: string;
  objectives: string[];
  topics: string[];
  tools: string[];
  learning_objectives: string[];
  tags: string[];
  solved: boolean;
  review_available: boolean;
  hint_count: number;
  unlocked_hints: UnlockedHint[];
  next_hint: NextHint | null;
  files: ChallengeFile[];
  lab: LabInfo | null;
}

export interface HintUnlockResponse {
  hint: UnlockedHint;
  next_hint: NextHint | null;
}

export interface SubmitResponse {
  status: 'correct' | 'incorrect' | 'already_solved';
  points_awarded: number;
  total_score: number;
  solved_count: number;
  challenge_id: string;
}

export interface Review {
  challenge_id: string;
  writeup_md: string;
  learning_objectives: string[];
}

export interface CategoryProgress {
  key: string;
  label: string;
  solved: number;
  total: number;
  points_earned: number;
  points_max: number;
  percent: number;
}

export interface ActivityItem {
  id: number;
  type: string;
  challenge_id: string;
  challenge_name: string;
  category: string;
  difficulty: string;
  metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface Dashboard {
  total_challenges: number;
  solved_challenges: number;
  unsolved_challenges: number;
  total_score: number;
  max_points: number;
  progress: CategoryProgress[];
  recent_activity: ActivityItem[];
}

export interface CategoryScore {
  key: string;
  label: string;
  solved: number;
  total: number;
  points: number;
  points_max: number;
}

export interface ScoreboardEntry {
  rank: number;
  username: string;
  display_name: string;
  score: number;
  solved_count: number;
  last_solved_at: string | null;
  category_scores: CategoryScore[];
  is_current_user: boolean;
}

export interface Scoreboard {
  entries: ScoreboardEntry[];
  current_user: ScoreboardEntry | null;
  total_participants: number;
  max_points: number;
}

export interface ApiErrorPayload {
  error?: {
    code?: string;
    message?: string;
    details?: unknown;
  };
}
