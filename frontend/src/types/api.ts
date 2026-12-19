export interface UpiReputation {
  upi_id: string;
  status: string;
  validated_reports: number;
  unverified_reports: number;
  source: string;
}

export interface UrlAnalysis {
  url: string;
  hostname: string;
  is_suspicious: boolean;
  characteristics: string[];
  reasons: string[];
}

export interface CommunicationResponse {
  analysis_id: string;
  message_status: string;
  risk_level: string;
  risk_score: number;
  extracted_upi_ids: string[];
  extracted_urls: string[];
  risk_reasons: string[];
  recommended_action: string;
  fraud_intelligence_status: string;
  source_module: string;
  details?: {
    ml_assessment?: {
      model_loaded: boolean;
      predicted_category: string;
      suspicious_probability: number;
      confidence: number;
      note: string;
    };
    upi_reputations: UpiReputation[];
    url_analyses: UrlAnalysis[];
  } | null;
}

export interface TransactionAssessmentRequest {
  transaction_id: string;
  sender_id: string;
  receiver_upi_id: string;
  amount: number;
  currency: string;
  transaction_type: string;
  timestamp: string;
  payment_purpose?: string;
  location_metadata?: string;
}

export interface TransactionAssessmentResponse {
  transaction_id: string;
  risk_level: string;
  risk_score: number;
  reasons: string[];
  recommended_action: string;
  source_module: string;
  details?: {
    sender_risk_score: number;
    receiver_risk_score: number;
    new_beneficiary: boolean;
    intelligence_status: string;
    assessment_method: string;
    history_availability: string;
    model_version: string;
    fraud_prediction?: boolean | null;
    fraud_probability?: number | null;
    model_name?: string | null;
    intelligence_indicators?: Array<{
      flag_id: number;
      analysis_id?: string | null;
      indicator_type: 'UPI' | 'URL';
      indicator_value: string;
      risk_score: number;
      risk_level?: string | null;
      evidence_status: 'UNVERIFIED' | 'REPORTED' | 'VALIDATED' | 'REJECTED';
    }>;
  } | null;
}

export interface ImageSecurity {
  risk_score: number;
  risk_level: string;
  flagged_for_review: boolean;
  indicators: Array<{
    indicator: string;
    severity: string;
    detail: string;
    metric?: string | number | string[];
  }>;
  metrics?: Record<string, unknown>;
  disclaimer?: string;
}

export interface ScreenshotVerificationResponse {
  verification_status: string;
  message: string;
  transaction_reference?: string | null;
  extracted_fields?: {
    amount?: number | null;
    receiver_upi_id?: string | null;
    payment_timestamp?: string | null;
    payment_status?: string | null;
  };
  matched_fields?: string[];
  mismatched_fields?: string[];
  ocr_missing_fields?: string[];
  ocr_warnings?: string[];
  ocr_error?: string | null;
  reasons?: string[];
  recommended_action?: string;
  payment_confirmation_status?: string;
  payment_confirmation_message?: string;
  risk_score?: number;
  risk_level?: string;
  payment_verification_risk?: {
    risk_score: number;
    risk_level: string;
  };
  image_tampering_risk?: {
    risk_score: number;
    risk_level: string;
    flagged_for_review: boolean;
  };
  image_security?: ImageSecurity;
  trusted_payment_status?: string;
  image_security_disclaimer?: string;
}

export interface QrPaymentSession {
  session_id: string;
  merchant_upi_id: string;
  merchant_name?: string | null;
  amount_paise?: number | null;
  currency: string;
  order_id?: string | null;
  order_reference?: string | null;
  transaction_reference?: string | null;
  upi_uri: string;
  payment_status: 'PENDING' | 'FAILED' | 'EXPIRED' | 'SUCCESS';
  transaction_id?: string | null;
  received_amount_paise?: number | null;
  payment_timestamp?: string | null;
  verification_status?: string | null;
  confirmation_method?: string | null;
  notification_evidence_status?: string | null;
  expiry_reason?: string | null;
  created_at: string;
  expires_at: string;
}

export interface MerchantProfile {
  merchant_id: string;
  user_id: string;
  merchant_name: string;
  shop_name: string;
  email: string;
  phone_number: string;
  registered_upi_id: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface MerchantOrder {
  order_id: string;
  merchant_id: string;
  product_name: string;
  description?: string | null;
  expected_amount_paise: number;
  currency: string;
  receiver_upi_id: string;
  order_status: string;
  payment_reference: string;
  created_at: string;
  expires_at: string;
  updated_at: string;
}

export interface SimulatedPayment {
  created: boolean;
  scenario: string;
  transaction_reference?: string | null;
  payment_status?: string | null;
  amount_paise?: number | null;
  receiver_upi_id?: string | null;
  source?: string | null;
}

export interface PaymentVerification {
  verification_id: string;
  order_id: string;
  transaction_reference: string;
  verification_status: string;
  amount_paise?: number | null;
  receiver_upi_id?: string | null;
  risk_level?: string | null;
  risk_reasons: string[];
  reasons: string[];
  order_status: string;
  source: string;
}

export interface PaymentStatus {
  order_id: string;
  verification_status: string;
  transaction_reference?: string | null;
}

export interface MerchantAlert {
  alert_id: string;
  order_id?: string | null;
  alert_type: string;
  severity: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface MerchantDashboard {
  merchant_name: string;
  shop_name: string;
  total_orders: number;
  verified_payments: number;
  pending_payments: number;
  failed_payments: number;
  unverified_claims: number;
  suspicious_claims: number;
  total_verified_amount_paise: number;
  fraud_alerts: number;
  daily_summary: { date: string; verified_amount_paise: number };
  monthly_summary: { month: string; verified_amount_paise: number };
  recent_transactions: Array<{
    order_id: string;
    transaction_reference: string;
    expected_amount_paise: number;
    received_amount_paise?: number | null;
    payment_status: string;
    verification_status: string;
    risk_level?: string | null;
    date_time: string;
  }>;
  recent_alerts: MerchantAlert[];
}

export interface FraudReportResponse {
  report_id: string;
  review_status: string;
  created_at: string;
}

export type AnalysisResult =
  | CommunicationResponse
  | TransactionAssessmentResponse
  | ScreenshotVerificationResponse;

export type AnalysisType = 'communication' | 'transaction' | 'screenshot';

export interface AnalysisRecord {
  id: string;
  type: AnalysisType;
  title: string;
  createdAt: string;
  riskLevel: string;
  riskScore: number | null;
  result: AnalysisResult;
}
