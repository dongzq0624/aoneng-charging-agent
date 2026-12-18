export type ChargerCategory = string;

export type ChargerStandard = '国标' | '欧标' | '美标';

export interface ChargerModel {
  id: number;
  name: string;
  model_code: string;
  category: ChargerCategory;
  rated_power_kw: number | string;
  connector_types: string[];
  input_voltage: string;
  phases: string;
  ip_rating: string | null;
  dimensions: string | null;
  weight_kg: number | string | null;
  features: string[];
  scenarios: string | null;
  reference_price: number | string | null;
  description: string | null;
  datasheet_name: string | null;
  image_url: string | null;
  status: string;
}

export interface UserSummary {
  id: number;
  username: string;
  email: string;
  displayName: string | null;
}

export interface AuthSession {
  user: UserSummary;
}

export interface ChatThread {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  additionalInfo?: AdditionalInfo[];
}

export interface ChatHistoryMessage {
  role: 'user' | 'assistant';
  content: string;
  additional_info?: unknown;
}

export interface ChatHistory {
  thread_id: string;
  messages: ChatHistoryMessage[];
  interrupt: TicketInterrupt | null;
  additional_info?: unknown;
}

export interface TicketDraft {
  station_name?: string | null;
  charger_code?: string | null;
  fault_code?: string | null;
  symptom?: string;
  contact_phone?: string | null;
  priority?: string | null;
  [key: string]: unknown;
}

export interface TicketInterrupt {
  type?: string;
  action: Array<'approve' | 'reject'>;
  confirm_info: string;
  ticket: TicketDraft;
}

export interface DocSource {
  source_id: string;
  document_name?: string | null;
  section_path?: string | string[] | null;
  content?: string | null;
  [key: string]: unknown;
}

export interface Charger {
  id: number;
  station_id: number;
  charger_code: string;
  model_id?: number | null;
  connector_type: string;
  max_power_kw: number | string;
  status: string;
  [key: string]: unknown;
}

export interface Tariff {
  id: number;
  station_id: number;
  period: string;
  time_range: string;
  electricity_fee: number | string;
  service_fee: number | string;
  effective_from?: string;
  [key: string]: unknown;
}

export interface Station {
  id: number;
  name: string;
  city: string;
  address: string;
  longitude?: number | string | null;
  latitude?: number | string | null;
  operator?: string | null;
  open_hours: string;
  status: string;
  total_chargers?: number;
  available_chargers?: number;
  chargers?: Charger[];
  tariffs?: Tariff[];
  [key: string]: unknown;
}

export interface FaultTicket {
  id?: number;
  ticket_no?: string;
  user_id?: number;
  station_name?: string | null;
  charger_code?: string | null;
  fault_code?: string | null;
  symptom?: string;
  contact_phone?: string | null;
  status?: string | null;
  priority?: string | null;
  created_at?: string | null;
  [key: string]: unknown;
}

export type AdditionalInfo =
  | { type: 'doc_sources'; title?: string; sources: DocSource[] }
  | { type: 'charger_models'; title: string; models: ChargerModel[] }
  | { type: 'stations'; title: string; stations: Station[] }
  | { type: 'tickets'; title: string; tickets: FaultTicket[] };

export type TransformerType = 'dedicated' | 'shared';

export interface CapacityScenarioConfig {
  code: string;
  name: string;
  description: string;
  simultaneity_factor: number;
  power_factor: number;
  load_rate: number;
  charger_efficiency: number;
  fixed_load_power_factor: number;
  default_charger_power_kw: number;
  min_transformer_kva: number;
  max_transformer_kva: number;
  sort_order: number;
  enabled: boolean;
}

export interface CapacityCalculationRequest {
  scene_code: string;
  transformer_capacity_kva: number;
  transformer_type: TransformerType;
  fixed_load_kw: number;
  parking_space_count?: number | null;
  charger_powers_kw: number[];
  simultaneity_factor?: number;
  power_factor?: number;
  load_rate?: number;
  charger_efficiency?: number;
}

export interface CapacityInputSummary {
  transformer_capacity_kva: number;
  transformer_type: TransformerType;
  fixed_load_kw: number;
  parking_space_count: number | null;
  charger_powers_kw: number[];
}

export interface BaseCapacitySummary {
  transformer_capacity_kva: number;
  usable_capacity_kva: number;
  fixed_load_capacity_kva: number;
  available_capacity_kva: number;
}

export interface CapacityCalculationStep {
  order: number;
  title: string;
  formula: string;
  substitution: string;
  result: string;
  unit: string | null;
  description: string;
}

export interface SchemeTier {
  charger_power_kw: number;
  unit_required_capacity_kva: number;
  count: number;
  demand_capacity_kva: number;
}

export interface CapacityScheme {
  strategy_code: string;
  strategy_name: string;
  description: string;
  recommended: boolean;
  tiers: SchemeTier[];
  installable_count: number;
  installed_power_kw: number;
  total_charger_demand_kva: number;
  remaining_capacity_kva: number;
  capacity_utilization_percent: number;
  transformer_load_rate_percent: number;
  parking_space_count: number | null;
  occupied_spaces: number;
  remaining_spaces: number | null;
  parking_limited: boolean;
  steps: CapacityCalculationStep[];
}

export interface CapacityCalculationResponse {
  scene: CapacityScenarioConfig;
  inputs: CapacityInputSummary;
  parameters: {
    simultaneity_factor: number;
    power_factor: number;
    load_rate: number;
    charger_efficiency: number;
    fixed_load_power_factor: number;
  };
  base_capacity: BaseCapacitySummary;
  schemes: CapacityScheme[];
  warnings: string[];
  assumptions: string[];
}
