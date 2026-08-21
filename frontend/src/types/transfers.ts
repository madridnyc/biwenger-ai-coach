export interface TransferPlayer {
  player_id: number;
  player_name: string;
  position: string;
  price: number;
  score: number;
  grade: string;
}

export interface TransferRecommendation {
  league_member_id: number;

  sold_player: TransferPlayer;
  purchased_player: TransferPlayer;

  current_balance: number;
  sale_price: number;
  purchase_price: number;
  balance_after_transfer: number;

  current_squad_value: number;
  projected_squad_value: number;

  current_average_score: number;
  projected_average_score: number;
  score_change: number;

  financially_viable: boolean;
  same_position: boolean;
  decision: string;

  reasons: string[];
}

export interface TransferOptimizationResponse {
  league_member_id: number;
  combinations_evaluated: number;
  viable_combinations: number;
  limit: number;
  same_position_only: boolean;
  recommendations: TransferRecommendation[];
}