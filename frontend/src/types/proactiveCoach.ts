export interface ProactiveCoachEvidence {
  source: string;
  description: string;
  value: unknown;
  weight: number;
}

export interface ProactiveCoachAction {
  conclusion_type: string;
  title: string;
  recommendation: string;
  explanation: string;
  priority: string;
  priority_score: number;
  confidence: number;
  expected_impact: number;
  player_ids: number[];
  evidence: ProactiveCoachEvidence[];
  warnings: string[];
}

export interface ProactiveCoachBrief {
  league_member_id: number;
  generated_at: string;

  headline: string;
  summary: string;

  requires_attention: boolean;
  overall_confidence: number;

  primary_action?: ProactiveCoachAction;

  actions: ProactiveCoachAction[];

  tools_used: string[];

  related_player_ids: number[];

  warnings: string[];
}