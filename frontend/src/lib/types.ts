/**
 * TypeScript types matching the backend Pydantic models.
 * Ensures type safety across the full-stack application.
 */

/** Component categories per piping industry MTO classification */
export type ComponentCategory =
  | "PIPE"
  | "FITTING"
  | "FLANGE"
  | "VALVE"
  | "GASKET"
  | "BOLT"
  | "SUPPORT";

/** Pipe end connection types */
export type EndType = "BW" | "SW" | "THD" | "FLGD";

/** Quantity unit types */
export type UnitType = "M" | "EA" | "SET" | "NO";

/** Job processing status */
export type JobStatus = "pending" | "processing" | "completed" | "failed";

/** Metadata extracted from the isometric drawing title block */
export interface DrawingMeta {
  drawing_no: string | null;
  revision: string | null;
  line_number: string | null;
  nps: string | null;
  material_class: string | null;
  service: string | null;
  design_pressure: string | null;
  design_temperature: string | null;
}

/** A single line item in the Material Take-Off */
export interface MTOItem {
  item_no: number;
  category: ComponentCategory;
  description: string;
  size_nps: string;
  schedule_rating: string | null;
  material_spec: string | null;
  end_type: EndType | null;
  quantity: number;
  unit: UnitType;
  length_m: number | null;
  confidence: number | null;
  remarks: string | null;
}

/** Aggregated summary of all MTO items */
export interface MTOSummary {
  total_pipe_length_m: number;
  fittings: number;
  flanges: number;
  valves: number;
  gaskets: number;
  bolt_sets: number;
  field_welds: number;
}

/** Complete MTO extraction result */
export interface MTOResult {
  drawing_meta: DrawingMeta;
  items: MTOItem[];
  summary: MTOSummary;
}

/** API response for job status queries */
export interface JobResponse {
  job_id: string;
  status: JobStatus;
  filename: string;
  created_at: string;
  completed_at: string | null;
  result: MTOResult | null;
  error: string | null;
  is_mock: boolean;
}

/** Health check response */
export interface HealthResponse {
  status: string;
  mock_mode: boolean;
  version: string;
}
