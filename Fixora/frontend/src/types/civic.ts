export interface PriorityFactor {
    factor: string;
    name: string;
    rawValue: string | number | boolean;
    normalizedScore: number;
    weight: number;
    contribution: number;
    explanation: string;
}

export interface PriorityAssessment {
    id: number;
    feedback_id: number;
    severity_score: number;
    population_score: number;
    urgency_score: number;
    public_safety_score: number;
    recurrence_score: number;
    priority_score: number;
    recommended_priority: string;
    factor_breakdown: PriorityFactor[];
    algorithm_version: string;
}

export interface PriorityDecision {
    id: number;
    feedback_id: number;
    officer_id: number;
    original_score: number | null;
    recommended_priority: string;
    final_priority: string;
    decision_type: string;
    reason: string | null;
    notes: string | null;
    created_at: string;
}

export interface SimilarFeedbackItem {
    id: number;
    title: string;
    tracking_code: string | null;
    status: string;
    location: string | null;
    similarity: number;
    reasons: string[];
}

export interface ClusterMember {
    id: number;
    cluster_id: number;
    feedback_id: number;
    similarity_score: number;
}

export interface ProblemCluster {
    id: number;
    name: string;
    summary: string | null;
    domain: string;
    district: string;
    department_assigned: string | null;
    priority: string;
    status: string;
    raw_total_population: number;
    deduplicated_population: number;
    review_notes: string | null;
    created_at: string;
    members: ClusterMember[];
}

export interface Organization {
    id: number;
    name: string;
    description: string | null;
    org_type: string;
    verified_status: string;
    verified_by_id?: number | null;
    verified_at?: string | null;
    verification_notes?: string | null;
    website?: string | null;
    contact_email?: string | null;
    contact_phone?: string | null;
    address?: string | null;
    district: string;
    state: string;
    areas_of_expertise: string[];
    available_resources?: string[];
    capacity_status?: string;
    max_active_projects?: number;
    available_for_matching?: boolean;
    is_sample_data: boolean;
    aishe_university_id?: number | null;
    aishe_college_id?: number | null;
    aishe_university?: AISHEUniversity | null;
    aishe_college?: AISHECollege | null;
    departments: Array<{
        id: number;
        name: string;
        code: string;
        description?: string | null;
        head_of_department?: string | null;
        source?: string;
        source_url?: string | null;
        verification_status?: string;
        is_archived?: boolean;
    }>;
    faculty_profiles: Array<{
        id: number;
        name: string;
        designation: string;
        expertise_areas: string[];
        research_interests?: string[];
        publication_count: number;
        previous_deployment_count: number;
        source?: string;
        source_url?: string | null;
        verification_status?: string;
        is_archived?: boolean;
    }>;
    laboratories: Array<{
        id: number;
        name: string;
        code: string;
        capabilities: string[];
        equipment_list?: string[];
        facility_description?: string | null;
        source?: string;
        source_url?: string | null;
        verification_status?: string;
        is_archived?: boolean;
    }>;
    industry_capability?: {
        id?: number;
        domains: string[];
        tech_stack: string[];
        mentorship_available: boolean;
        funding_available: boolean;
        equipment_available: boolean;
        api_access_available: boolean;
        deployment_support: boolean;
        details?: Record<string, unknown> | null;
        source?: string;
        source_url?: string | null;
        verification_status?: string;
    } | null;
}

export interface InnovationChallenge {
    id: number;
    reference_number: string;
    title: string;
    description: string;
    problem_statement: string | null;
    domain: string;
    department: string | null;
    district: string;
    priority: string;
    status: string;
    required_expertise: string[];
    required_capabilities?: string[];
    suggested_org_types?: string[];
    complexity_level?: string;
    ai_summary?: string | null;
    estimated_beneficiaries: number;
    created_at: string;
}

export interface UniversityMatch {
    university_id: number;
    university_name?: string;
    rank: number;
    total_score: number;
    score_coverage: number;
    why_recommended: string;
    factor_breakdown: Array<{ factor: string; name?: string; rawScore: number; weight: number; contribution: number }>;
}

export interface IndustryMatch {
    industry_org_id: number;
    industry_org_name?: string;
    rank: number;
    total_score: number;
    why_recommended: string;
}

export interface Team {
    id: number;
    name: string;
    university_id: number | null;
    challenge_id: number | null;
    members: Array<{ id: number; user_id: number; role: string; status: string }>;
}

export interface Proposal {
    id: number;
    challenge_id: number;
    team_id: number;
    title: string;
    problem_understanding: string;
    proposed_solution: string;
    technical_approach: string;
    implementation_plan: string;
    expected_beneficiaries: number;
    status: string;
    created_at: string;
}

export interface Project {
    id: number;
    challenge_id: number;
    proposal_id: number | null;
    team_id: number;
    title: string;
    description: string | null;
    department: string | null;
    status: string;
    current_irl: string;
    repository_url?: string | null;
    prototype_url?: string | null;
    documentation_url?: string | null;
    completion_report?: string | null;
    created_at: string;
}

export interface IRLDefinition {
    level: string;
    label: string;
    name: string;
    order: number;
}

export interface NotificationItem {
    id: number;
    title: string;
    message: string;
    type: string;
    resource_type: string | null;
    resource_id: string | null;
    is_read: boolean;
    created_at: string;
}

export interface AuditEventItem {
    id: number;
    actor_id: number | null;
    actor_role: string;
    action: string;
    resource_type: string;
    resource_id: string;
    reason: string | null;
    created_at: string;
}

export interface AISHEUniversity {
  id: number;
  aishe_code: string;
  name: string;
  state: string | null;
  district: string | null;
  website?: string | null;
  establishment_year: number | null;
  location: string | null;
  university_type: string | null;
  source_dataset?: string | null;
  source_file?: string | null;
  created_at?: string | null;
  registered_organization_id?: number | null;
  registered_verification_status?: string | null;
}

export interface AISHECollege {
  id: number;
  aishe_code: string;
  name: string;
  state: string | null;
  district: string | null;
  management: string | null;
  college_type: string | null;
  website?: string | null;
  establishment_year?: number | null;
  location?: string | null;
  reported_university_code?: string | null;
  reported_university_name: string | null;
  reported_university_type?: string | null;
  parent_university_id?: number | null;
  parent_relationship_status: string;
  created_at?: string | null;
  registered_organization_id?: number | null;
  registered_verification_status?: string | null;
}

export interface AISHEStats {
  total_universities: number;
  total_colleges: number;
  states_covered: number;
  unmatched_colleges: number;
  last_import: string | null;
}

export interface PaginatedUniversities {
  items: AISHEUniversity[];
  total: number;
  page: number;
  page_size: number;
  total_pages?: number;
}

export interface PaginatedColleges {
  items: AISHECollege[];
  total: number;
  page: number;
  page_size: number;
  total_pages?: number;
}

export interface SmartMatchDimension {
  dimension: string;
  label: string;
  weight: number;
  raw_score: number;
  weighted_contribution: number;
  evidence: string[];
}

export interface SmartMatchRecommendation {
  id: number;
  challenge_id: number;
  organization_id: number;
  organization_name: string;
  org_type: string;
  verified_status: string;
  aishe_linked: boolean;
  district: string;
  state: string;
  is_sample_data: boolean;
  total_score: number;
  match_category: 'STRONG_MATCH' | 'MODERATE_MATCH' | 'SUPPORTING_MATCH' | 'LOW_MATCH' | string;
  confidence_level: 'HIGH' | 'MEDIUM' | 'LOW' | string;
  score_coverage: number;
  domain_match_score: number;
  capability_match_score: number;
  geographic_proximity_score: number;
  resource_readiness_score: number;
  support_fit_score: number;
  track_record_score: number;
  capacity_fit_score: number;
  credibility_score: number;
  rank: number;
  matched_capabilities: string[];
  missing_capabilities: string[];
  recommended_collaboration_type: string;
  dimension_breakdown: SmartMatchDimension[];
  why_recommended: string;
  algorithm_version: string;
  admin_status: string;
  review_notes?: string | null;
  generated_at?: string | null;
}

export interface AISHEOutreachItem {
  aishe_kind: string;
  aishe_id: number;
  aishe_code: string;
  name: string;
  district: string | null;
  state: string | null;
  website?: string | null;
  establishment_year?: number | null;
  institution_type: string;
  specialization?: string | null;
  is_registered_partner: boolean;
  outreach_label?: string;
  outreach_score?: number;
  match_reasons?: string[];
  data_limitation_note?: string;
}

export interface CollaborationItem {
  id: number;
  challenge_id: number | null;
  challenge_title?: string | null;
  project_id: number | null;
  industry_org_id: number;
  organization_name?: string | null;
  organization_type?: string | null;
  smart_match_id?: number | null;
  proposed_by_type: string;
  collaboration_type: string;
  description: string;
  resource_commitment?: string | null;
  status: string;
  status_notes?: string | null;
  approved_at?: string | null;
  partner_responded_at?: string | null;
  created_at?: string | null;
}


