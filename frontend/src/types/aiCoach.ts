export interface AICoachSuggestion {
  label: string;
  message: string;
}

export interface AICoachRelatedPlayer {
  player_id: number;
  player_name: string;
}

export interface AICoachResponse {
  league_member_id: number;
  generated_at: string;

  message: string;
  intent: string;
  confidence: number;

  related_player_ids: number[];
  related_players: AICoachRelatedPlayer[];

  suggestions: AICoachSuggestion[];
  warnings: string[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;

  createdAt: string;
  intent?: string;
  confidence?: number;

  relatedPlayerIds?: number[];
  relatedPlayers?: AICoachRelatedPlayer[];

  suggestions?: AICoachSuggestion[];
  warnings?: string[];
  isError?: boolean;
}