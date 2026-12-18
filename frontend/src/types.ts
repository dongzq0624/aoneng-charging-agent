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
