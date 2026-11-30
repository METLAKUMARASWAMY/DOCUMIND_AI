export type UserRole =
  | "ADMIN"
  | "PROCESSOR"
  | "REVIEWER"
  | "SENIOR_REVIEWER"
  | "COMPLIANCE_OFFICER"
  | "AUDITOR"
  | "VIEWER";

export interface AuthUser {
  user_id: string;
  name: string;
  email: string;
  role: UserRole;
  tenant_id: string;
  active: boolean;
}

export interface BoundingBox {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface Evidence {
  evidence_id: string;
  document_id: string;
  page_number: number;
  source_text: string;
  bounding_box?: BoundingBox | null;
  model_confidence: number;
  model_name: string;
  model_version: string;
  processing_timestamp: string;
  reviewer_status: string;
  metadata?: Record<string, unknown>;
}

export type VisionSemanticType =
  | "DATE"
  | "DATETIME"
  | "PERSON"
  | "ORGANISATION"
  | "MONEY"
  | "NUMBER"
  | "QUANTITY"
  | "PERCENTAGE"
  | "PHONE"
  | "EMAIL"
  | "ADDRESS"
  | "BANK_ACCOUNT"
  | "IDENTIFIER"
  | "DOCUMENT_REFERENCE"
  | "CURRENCY"
  | "PRODUCT"
  | "TEXT"
  | "BOOLEAN"
  | "URL";

export interface GenericDiscoveredField {
  field_id: string;
  raw_label: string;
  normalized_label: string;
  raw_value: string;
  normalized_value: string;
  page: number;
  label_bbox: BoundingBox;
  value_bbox: BoundingBox;
  confidence: number;
  source_engine: string;
  semantic_type_if_known?: VisionSemanticType | null;
  semantic_mapping_confidence?: number | null;
  evidence: Evidence;
  alternatives: Array<Record<string, unknown>>;
  review_required: boolean;
  metadata: Record<string, unknown>;
}

export interface TypedVisionEntity {
  entity_id: string;
  raw_value: string;
  normalized_value: string;
  semantic_type: VisionSemanticType;
  confidence: number;
  validator_valid: boolean;
  validation_reasons: string[];
  context: Record<string, unknown>;
  evidence_ids: string[];
  alternatives: Array<Record<string, unknown>>;
  conflict_ids: string[];
  review_required: boolean;
}

export interface VerifiedVisionFact {
  fact_id: string;
  field_id: string;
  name: string;
  value: string;
  normalized_value?: string | null;
  semantic_type?: VisionSemanticType | null;
  evidence_id: string;
  reviewer_status: string;
  reviewer?: string | null;
  verified_at?: string | null;
}

export interface VisionSchemaProfile {
  mode: "A" | "B" | "C";
  schema_status: "registered" | "inferred" | "generic";
  schema_id?: string | null;
  schema_version: string;
  selection_source: string;
}

export interface OCRWord {
  word_id: string;
  text: string;
  confidence: number;
  polygon: number[][];
  bounding_box: BoundingBox;
  page: number;
  line_id: string;
  block_id: string;
  reading_order: number;
  review_required: boolean;
  model_name: string;
  model_version: string;
  preprocessing_variant?: string;
  ocr_pass?: string;
}

export interface LayoutRegion {
  region_id: string;
  region_type: string;
  page_number: number;
  bounding_box: BoundingBox;
  text: string;
  confidence: number;
  reading_order: number;
  model_name: string;
  model_version: string;
}

export interface VisualDetection {
  detection_id: string;
  detection_class: string;
  page_number: number;
  bounding_box: BoundingBox;
  confidence: number;
  cropped_evidence_path?: string | null;
  model_name: string;
  model_version: string;
  reviewer_status: string;
  notes: string[];
}

export interface TamperRegion {
  region_id: string;
  manipulation_class: string;
  bounding_box: BoundingBox;
  screening_score: number;
  cropped_evidence_path?: string | null;
}

export interface TamperAnalysis {
  analysis_id: string;
  page_number: number;
  screening_score: number;
  tampering_probability?: number | null;
  calibrated: boolean;
  heatmap_path?: string | null;
  suspicious_regions: TamperRegion[];
  explanation: string;
  model_name: string;
  model_version: string;
  reviewer_status: string;
}

export interface ExtractedField {
  field_id: string;
  name: string;
  schema_field?: string | null;
  display_name?: string | null;
  value: string;
  normalized_value?: string | null;
  confidence: number | null;
  ocr_confidence?: number | null;
  extraction_confidence?: number | null;
  validation_confidence?: number | null;
  agreement_confidence?: number | null;
  calibrated_confidence?: number | null;
  combined_confidence?: number | null;
  evidence: Evidence;
  model_name: string;
  model_version: string;
  target_model?: string | null;
  confidence_components: Record<string, number | null>;
  calibrated: boolean;
  extractor?: string;
  verification_status?: string;
  required?: boolean;
  reviewer_status: string;
  reviewed_value?: string | null;
}

export interface RiskIndicator {
  risk_id: string;
  indicator_id?: string | null;
  title: string;
  severity: "info" | "low" | "medium" | "high" | "critical";
  category: string;
  description: string;
  recommended_action: string;
  rule_id?: string;
  affected_fields?: string[];
  page_numbers?: number[];
  bounding_boxes?: BoundingBox[];
  confidence?: number | null;
  review_status?: string;
  evidence: Evidence[];
  reviewer_status: string;
  model_name: string;
  model_version: string;
  model_or_rule?: string;
}

export interface DuplicateCandidate {
  duplicate_id: string;
  status: string;
  matched_document_id?: string | null;
  matched_filename?: string | null;
  similarity: number;
  evidence: Evidence[];
  reason: string;
}

export interface TableResult {
  table_id: string;
  page_number: number;
  markdown: string;
  html: string;
  rows: string[][];
  bounding_box: BoundingBox;
  confidence: number;
  structure_status: "structured" | "table_uncertain";
  uncertainty_reasons: string[];
  model_name: string;
  model_version: string;
}

export interface PageArtifact {
  page_number: number;
  original_image_path: string;
  processed_image_path: string;
  enhanced_image_path?: string | null;
  grayscale_image_path?: string | null;
  binary_image_path?: string | null;
  width: number;
  height: number;
  dpi: number;
  source_kind: string;
  native_text_available: boolean;
}

export interface AuditEvent {
  event_id: string;
  document_id: string;
  actor: string;
  event_type: string;
  message: string;
  created_at: string;
  metadata: Record<string, unknown>;
}

export interface ReviewTask {
  review_id: string;
  document_id: string;
  status: string;
  priority: string;
  reasons: string[];
  reason_labels: string[];
  assigned_role: string;
  assigned_reviewer?: string | null;
  thumbnail_url?: string | null;
  filename?: string | null;
  document_type?: string | null;
  page_count?: number | null;
  confidence_status: string;
  confidence_value?: number | null;
  expected_required_fields?: number | null;
  unresolved_required_fields?: number | null;
  reviewer_comments: string;
  created_at: string;
  updated_at: string;
  history: AuditEvent[];
}

export interface ReviewQueueResponse {
  total: number;
  unfiltered_total: number;
  page: number;
  page_size: number;
  total_pages: number;
  reviews: ReviewTask[];
  facets: {
    document_types: string[];
    priorities: string[];
    reasons: Array<{ value: string; label: string }>;
    assignees: string[];
    statuses: string[];
  };
}

export interface ReviewQueueFilters {
  search?: string;
  document_type?: string;
  priority?: string;
  reason?: string;
  assignee?: string;
  status?: string;
  sort_by?: string;
  sort_direction?: string;
  page?: number;
  page_size?: number;
}

export interface ApprovalPolicyBlocker {
  code: string;
  message: string;
  overrideable: boolean;
  affected_fields: string[];
  evidence_ids: string[];
}

export interface ApprovalPolicy {
  allowed: boolean;
  mode: "ordinary" | "manual_override" | "blocked";
  blockers: ApprovalPolicyBlocker[];
  observed_conditions: ApprovalPolicyBlocker[];
  manual_override_available: boolean;
  manual_override_required: boolean;
  required_confirmed_fields: string[];
  required_evidence_ids: string[];
  confidence_threshold: number;
  message: string;
  fraud_second_reviewer_required?: boolean;
}

export interface ReviewDecisionPayload {
  procurement_finding_version?: number;
  comment: string;
  approval_reason?: string;
  manual_verification_completed?: boolean;
  confirmed_fields?: Record<string, string>;
  confirmation_acknowledged?: boolean;
  evidence_ids?: string[];
  decision_rationale?: string;
  automated_indicators_acknowledged?: boolean;
  reauthentication_token?: string;
  second_reviewer_email?: string;
  second_reviewer_approved?: boolean;
}

export interface GraphProjection {
  nodes: GraphNode[];
  edges: GraphEdge[];
  evidence_policy: string;
  schema_version: string;
  preferred_backend: string;
  active_backend: string;
  legend?: Record<string, unknown>;
}

export interface GraphNode extends Record<string, unknown> {
  id: string;
  type: string;
  label: string;
  display_label?: string;
  document_id?: string;
  source_page?: number;
  evidence_id?: string | null;
  bounding_boxes?: BoundingBox[];
  status?: string;
  review_status?: string;
  verification_status?: string;
  source_text?: string;
  source_field_id?: string | null;
  extractor_version?: string;
  pipeline_version?: string;
}

export interface GraphEdge extends Record<string, unknown> {
  id: string;
  source: string;
  target: string;
  type: string;
  label?: string;
  document_id?: string;
  source_page?: number;
  evidence_id?: string | null;
  evidence_text?: string;
  bounding_boxes?: BoundingBox[];
  confidence?: number | null;
  status?: "verified" | "proposed" | "conflict" | "rejected";
  verification_eligible?: boolean;
  source_linked?: boolean;
  source_field?: string | null;
  source_field_id?: string | null;
  verification_status?: string;
  extractor_version?: string;
  pipeline_version?: string;
}

export interface VisionDocument {
  document_id: string;
  case_id: string;
  filename: string;
  tenant_id: string;
  status: string;
  document_type: string;
  file_hash: string;
  perceptual_hash?: string | null;
  visual_embedding_model?: string | null;
  original_storage_path?: string | null;
  parsed_text: string;
  page_count: number;
  page_artifacts: PageArtifact[];
  quality: Array<Record<string, unknown>>;
  ocr_words: OCRWord[];
  layout_regions: LayoutRegion[];
  tables: TableResult[];
  visual_detections: VisualDetection[];
  tamper_analysis: TamperAnalysis[];
  extracted_fields: ExtractedField[];
  generic_fields: GenericDiscoveredField[];
  typed_entities: TypedVisionEntity[];
  verified_facts: VerifiedVisionFact[];
  schema_profile: VisionSchemaProfile;
  confidence_summary: {
    mean_ocr_confidence: number | null;
    mean_extraction_confidence: number | null;
    mean_field_confidence: number | null;
    mean_calibrated_confidence: number | null;
    approved_field_confidence: number | null;
    ocr_word_count: number;
    field_count: number;
    approved_field_count: number;
    confidence_available: boolean;
    calculation_version: string;
  };
  field_completeness: {
    schema_available: boolean;
    document_type: string;
    required_fields: string[];
    optional_fields: string[];
    extracted_fields: string[];
    missing_required_fields: string[];
    invalid_fields: string[];
    disputed_fields: string[];
    manually_resolved_fields: string[];
    required_matched_fields: string[];
    optional_extracted_fields: string[];
    duplicate_fields: string[];
    required_expected_count: number | null;
    required_matched_count: number | null;
    required_missing_count: number | null;
    optional_extracted_count: number;
    total_extracted_count: number;
    duplicates_rejected_count: number;
    disputed_count: number;
    expected_required_count: number | null;
    extracted_count: number;
    unresolved_required_count: number | null;
    exact_schema?: string | null;
    fallback_schema?: string | null;
    generic_schema?: string | null;
    selected_schema?: string | null;
    schema_source?: string;
    schema_path?: string[];
    fallback_used?: boolean;
  };
  processing_warnings: RiskIndicator[];
  risk_indicators: RiskIndicator[];
  language_analysis: {
    detected_languages: Array<{
      language: string;
      script: string;
      character_count: number;
      ratio: number;
      confidence: number | null;
    }>;
    valid_character_count: number;
    secondary_language_ratio: number;
    secondary_language_characters: number;
    confidence: number | null;
    sample_text: string;
    mixed_language_routing: boolean;
    decision_reason: string;
  };
  duplicate_candidates: DuplicateCandidate[];
  anomaly_analysis: Array<Record<string, unknown>>;
  graph: GraphProjection;
  model_runs: Array<Record<string, unknown>>;
  model_routing: Record<string, unknown>;
  review_task?: ReviewTask | null;
  audit_events: AuditEvent[];
  created_at: string;
  updated_at: string;
  metadata: Record<string, unknown>;
}

export interface Citation {
  document_id: string;
  filename?: string | null;
  page_number: number;
  source_text: string;
  bounding_boxes: BoundingBox[];
  chunk_id?: string | null;
  evidence_id?: string | null;
  retrieval_score?: number | null;
  model_confidence: number;
  reviewer_status: string;
  extraction_status: string;
  evidence_type: string;
}

export interface ClarificationOption {
  option_id: string;
  label: string;
  resolved_question: string;
  query_type: string;
}

export interface RetrievalTrace {
  trace_id: string;
  sources_checked: string[];
  candidate_counts: Record<string, number>;
  selected_evidence: string[];
  retrieval_duration_ms: number;
  retriever_versions: Record<string, string>;
  /** The embedding backend that actually produced the vectors searched. */
  embedding_backend?: string;
  embedding_model?: string;
  /** False when matching is lexical rather than semantic. */
  semantic_matching?: boolean;
}

export interface AskCalculationInput {
  document_id: string;
  document_type: string;
  role: string;
  field_name: string;
  raw_value: string;
  normalized_value: string;
  value_type: string;
  currency?: string | null;
  evidence_id?: string | null;
  page_number?: number | null;
  reviewer_status: string;
}

export interface AskCalculationTrace {
  operation:
    | "sum"
    | "count_verified_invoices"
    | "invoice_po_difference"
    | "percentage_variance"
    | "date_interval";
  inputs: AskCalculationInput[];
  result?: string | null;
  result_type: string;
  currency?: string | null;
  unit?: string | null;
  formula: string;
  calculation_version: string;
}

/** One disclosed reduction in answer quality, from the backend. */
export interface AnswerDegradation {
  component: string;
  stage: string;
  detail: string;
  impact: string;
}

export interface AskResponse {
  procurement_case?: ProcurementLink | null;
  question_id: string;
  answer: string;
  answer_status: "supported" | "partially_supported" | "not_found" | "clarification_needed";
  query_type: string;
  citations: Citation[];
  confidence: number;
  reasoning_summary: string;
  requires_review: boolean;
  generator_name: string;
  generator_version: string;
  retriever: string;
  retrieval_path: string;
  scope: {
    scope: string;
    document_count: number;
    documents: Array<{
      document_id: string;
      filename: string;
      document_type: string;
      thumbnail_url: string;
      page_count: number;
      field_count: number;
      processing_version: string;
    }>;
  };
  broader_scope_available: boolean;
  /** Fallbacks the backend took. Empty means nothing was degraded. */
  degradations: AnswerDegradation[];
  degraded: boolean;
  calculation_trace?: AskCalculationTrace | null;
  conversation_id?: string | null;
  resolved_question?: string | null;
  clarification_options: ClarificationOption[];
  retrieval_trace_id?: string | null;
  retrieval_trace?: RetrievalTrace | null;
  reranker: string;
  graph_paths: Array<{
    path_id: string;
    document_id: string;
    node_ids: string[];
    relationships: string[];
    display_path: string;
    explanation: string;
    verification_status: string;
    evidence_id?: string | null;
    source_page: number;
    source_text: string;
    source_field?: string | null;
  }>;
}

export interface FinanceNarrative {
  narrative_id: string;
  tenant_id: string;
  narrative_type: string;
  narrative: string;
  calculations: Array<{
    trace_id: string;
    label: string;
    value: string;
    currency?: string | null;
    source_document_ids: string[];
    source_evidence_ids: string[];
    date_range: Record<string, string | null>;
    calculation_function: string;
    verification_status: string;
  }>;
  citations: Citation[];
  document_ids: string[];
  all_values_verified: boolean;
  answer_status: string;
  created_at: string;
  generated_by: string;
  identity_hash: string;
  version: number;
  source_data_version: string;
  supersedes?: string | null;
  status: string;
  request_scope: Record<string, unknown>;
}

export interface ReportRecord {
  report_id: string;
  tenant_id: string;
  report_type: string;
  title: string;
  document_ids: string[];
  content: Record<string, unknown>;
  generated_by: string;
  created_at: string;
  object_uri?: string | null;
  identity_hash: string;
  version: number;
  source_data_version: string;
  supersedes?: string | null;
  status: string;
  template_version: string;
  request_scope: Record<string, unknown>;
}

export interface ApiEnvelope<T> {
  success: boolean;
  case_id?: string | null;
  data: T;
  errors: unknown[];
}

export interface ProcurementLink {
  invoice_id: string;
  version: number;
}

export interface ProcurementRow {
  document_id: string;
  filename: string;
  document_version: number;
  page_number: number;
  row_id: string;
  bounding_boxes: BoundingBox[];
  source_text: string;
  kind: "order" | "invoice" | "receipt";
  reference: string;
  item: string;
  quantity: string;
  unit: string;
}

export interface ProcurementFinding extends ProcurementLink {
  current_version: number;
  versions: number[];
  review_id: string | null;
  state: "open" | "cleared" | "needs_review";
  supplier_id: string;
  purchase_order: string;
  invoice_number: string;
  ordered: string | null;
  billed: string | null;
  received: string | null;
  excess: string | null;
  exposure: string | null;
  currency: string | null;
  unit: string | null;
  formula: string | null;
  rule: string;
  issues: string[];
  rows: ProcurementRow[];
  decisions: { status: string; comment: string; actor: string; timestamp: string }[];
}

export interface ExploreSupplier {
  id: string;
  name: string;
  aliases: string[];
  order_count: number;
}

export interface ExploreEdge {
  document_id: string;
  reference: string;
  kind: "order" | "invoice" | "receipt";
  observed_name: string;
  evidence: (Pick<
    Citation,
    "filename" | "document_id" | "source_text" | "page_number" | "bounding_boxes" | "evidence_id"
  > & {
    document_version: number;
  })[];
}

export interface ExploreProjection {
  backend: string;
  total: number;
  suppliers?: ExploreSupplier[];
  supplier?: ExploreSupplier;
  orders?: { reference: string; document_count: number }[];
  edges?: ExploreEdge[];
}
