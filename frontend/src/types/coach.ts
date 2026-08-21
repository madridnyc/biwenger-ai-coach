export type PlayerStatusLevel =
  | "positive"
  | "warning"
  | "danger"
  | "neutral"
  | "info";

export interface PlayerStatusBadge {
  code: string;
  label: string;
  level: PlayerStatusLevel;
  tooltip: string | null;
}

export interface LineupPlayer {
  squad_player_id: number;
  player_id: number;
  player_name: string;

  photo_url: string | null;

  position: string;

  team_name: string | null;
  team_logo_url: string | null;

  score: number;
  grade: string;

  fixture_adjustment: number;

  fixture_context_score:
    number | null;

  fixture_context_level:
    string | null;

  opponent_name: string | null;
  is_home: boolean | null;

  fixture_reason: string | null;
  fixture_confidence:
    number | null;

  current_value: number;
  price_increment: number;

  injured: boolean;

  status: string;
  status_info: string | null;

  starting_probability: number;
  expected_minutes: number;

  availability_status: string;

  is_captain: boolean;

  status_badges:
    PlayerStatusBadge[];
}

export interface CaptainCandidate {
  squad_player_id: number;
  player_id: number;
  player_name: string;
  position: string;

  photo_url: string | null;

  team_name: string | null;
  team_logo_url: string | null;

  captain_score: number;

  player_score: number;

  predicted_points: number;
  next_fixture_points: number;

  current_average_points: number;
  prediction_confidence: number;

  expected_minutes: number;
  starting_probability: number;

  fixture_context_score:
    number | null;

  fixture_context_level:
    string | null;

  fixture_adjustment: number;

  opponent_name: string | null;
  is_home: boolean | null;

  reasons: string[];
}

export interface GoalscorerCandidate {
  squad_player_id: number;
  player_id: number;
  player_name: string;
  position: string;

  photo_url: string | null;

  team_name: string | null;
  team_logo_url: string | null;

  goalscorer_score: number;

  player_score: number;

  predicted_points: number;
  next_fixture_points: number;

  current_average_points: number;
  prediction_confidence: number;

  expected_minutes: number;
  starting_probability: number;

  fixture_context_score:
    number | null;

  fixture_context_level:
    string | null;

  fixture_adjustment: number;

  opponent_name: string | null;
  is_home: boolean | null;

  reasons: string[];
}

export interface CoachPlan {
  league_member_id: number;
  generated_at: string;

  formation: string | null;
  complete_lineup: boolean;

  starting_lineup: LineupPlayer[];
  bench: LineupPlayer[];

  captain:
    CaptainCandidate | null;

  goalscorer:
    GoalscorerCandidate | null;

  expected_points: number;
  lineup_score: number;
  lineup_average_score: number;

  confidence: number;

  warnings: string[];
}

export interface PlanningResult {
  plan: CoachPlan;
  diff: unknown;
}

export interface RealSyncResponse {
  league_member_id: number;
  balance: number;

  squad_count: number;
  market_count: number;
  teams_count: number;
  fixtures_count: number;

  players_created: number;
  players_updated: number;
  snapshots_created: number;
}

export interface PlayerPrediction {
  player_id: number;
  player_name: string;

  next_fixture_points: number;
  confidence: number;

  player_score: number;
  player_grade: string | null;

  historical_points_reference:
    number;

  position_baseline: number;

  fixture_context_score:
    number | null;

  fixture_context_level:
    string | null;

  fixture_adjustment: number;

  opponent_name: string | null;
  is_home: boolean | null;

  expected_minutes: number;
  starting_probability: number;

  injured: boolean;

  reasons: string[];
  warnings: string[];
}

export interface PlayerRole {
  player_id: number;
  player_name: string;
  position: string;

  primary_role: string;
  primary_role_name: string;

  secondary_role:
    string | null;

  secondary_role_name:
    string | null;

  attack_rating: number;
  defense_rating: number;
  creation_rating: number;
  reliability_rating: number;

  goal_probability: number;
  assist_probability: number;
  clean_sheet_probability: number;

  card_risk: number;
  rotation_risk: number;

  expected_minutes: number;
  starting_probability: number;

  confidence: number;

  reasons: string[];
  warnings: string[];
}

export interface PlayerScoreComponent {
  name: string;
  score: number;
  maximum: number;
  reason: string;
}

export interface PlayerScore {
  player_id: number;
  player_name: string;

  score: number;
  grade: string;

  confidence: number;
  data_phase: string;

  action: string;
  recommendation_level: string;

  components:
    PlayerScoreComponent[];
}

export interface PlayerPriceHistoryPoint {
  captured_at: string;

  price: number;
  fantasy_price: number;
  price_increment: number;
}

export interface PlayerTransferHistoryItem {
  id: number;

  executed_at: string;
  price: number;

  transfer_type: string;

  buyer_name: string;
  seller_name: string;
}

export interface PlayerHistory {
  player_id: number;
  player_name: string;

  price_history:
    PlayerPriceHistoryPoint[];

  transfers:
    PlayerTransferHistoryItem[];
}