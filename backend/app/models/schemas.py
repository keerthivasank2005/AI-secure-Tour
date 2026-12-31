from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    phone: Optional[str] = None
    role: str = "TOURIST"
    preferred_language: str = "en"


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    device_fingerprint: Optional[str] = "browser-client-default"
    device_name: Optional[str] = "Standard Web/Mobile Device"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: str
    role: str
    preferred_language: str
    mfa_required: bool = False


class UserProfile(BaseModel):
    id: str
    email: str
    full_name: str
    phone: Optional[str]
    role: str
    preferred_language: str
    is_mfa_enabled: bool
    created_at: datetime


class LocationUpdate(BaseModel):
    user_id: Optional[str] = None
    latitude: float
    longitude: float
    speed: Optional[float] = 0.0
    accuracy: Optional[float] = 5.0
    timestamp: Optional[datetime] = None
    is_mock: Optional[bool] = False
    device_fingerprint: Optional[str] = None


class RiskZone(BaseModel):
    id: int
    name: str
    zone_type: str
    coordinates: List[List[float]]
    base_risk: int
    description: str
    night_multiplier: float = 1.5
    active_alerts: Optional[str] = None


class SHAPFactor(BaseModel):
    feature_name: str
    display_name: str
    impact: float
    description: str


class RiskScoreResponse(BaseModel):
    user_id: str
    safety_risk: float
    security_risk: float
    gps_integrity_score: float
    device_trust_score: float
    composite_trust_score: float
    level: str
    shap_factors: List[SHAPFactor]
    zone_name: Optional[str] = "Standard City Corridor"
    zone_type: Optional[str] = "LOW_RISK"
    adaptive_checkin_recommended: bool = False
    panic_ui_required: bool = False
    timestamp: datetime


class CheckinAction(BaseModel):
    user_id: str
    response: str
    location: Optional[Dict[str, float]] = None


class SecurityEvent(BaseModel):
    id: Optional[int] = None
    user_id: Optional[str] = None
    ip_address: str
    event_type: str
    severity: str
    details: Dict[str, Any]
    created_at: datetime


class HoneytokenHit(BaseModel):
    endpoint: str
    client_ip: str
    user_agent: Optional[str]
    headers: Dict[str, str]
    triggered_at: datetime


class GPSIntegrityReport(BaseModel):
    is_valid: bool
    integrity_score: float
    anomaly_detected: Optional[str] = None
    calculated_speed_kmh: Optional[float] = None
    distance_jump_meters: Optional[float] = None
    time_delta_seconds: Optional[float] = None
    recommendation: str


class ConsentData(BaseModel):
    share_exact_location: bool = True
    share_medical_info: bool = True
    share_last_known_route: bool = True
    share_device_telemetry: bool = True
    consent_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SOSRequest(BaseModel):
    tourist_id: Optional[str] = None
    tourist_name: Optional[str] = "Tourist"
    emergency_type: Optional[str] = "unspecified"
    latitude: float
    longitude: float
    speed: Optional[float] = 0.0
    device_fingerprint: Optional[str] = None
    notes: Optional[str] = None
    consent: Optional[ConsentData] = None
    idempotency_key: Optional[str] = None
    is_demo: bool = False


class EmergencyResponse(BaseModel):
    id: int
    user_id: str
    tourist_name: str
    emergency_type: str
    latitude: float
    longitude: float
    status: str
    is_demo: bool = False
    safety_risk: Optional[float] = None
    security_risk: Optional[float] = None
    emergency_trust_score: Optional[float] = None
    trust_level: str = "PENDING"
    shap_factors: List[SHAPFactor] = Field(default_factory=list)
    idempotency_key: Optional[str] = None
    assigned_operator: Optional[str] = None
    operator_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class EmergencyTypeUpdate(BaseModel):
    emergency_type: str


class AuditLogEntry(BaseModel):
    id: int
    actor_id: Optional[str] = None
    actor_role: str
    action: str
    target_table: str
    target_id: Optional[str] = None
    reason: Optional[str] = None
    occurred_at: datetime


class EmergencyStatusUpdate(BaseModel):
    status: str
    operator_id: Optional[str] = None
    operator_notes: Optional[str] = None


class GroupCreateRequest(BaseModel):
    group_name: str
    leader_id: str
    leader_name: str
    max_radius_meters: float = 150.0
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class GroupJoinRequest(BaseModel):
    join_code: str
    user_id: str
    user_name: str
    latitude: float
    longitude: float


class GroupMemberStatus(BaseModel):
    user_id: str
    user_name: str
    latitude: float
    longitude: float
    distance_from_leader: float
    is_drifted: bool
    safety_level: str
    last_updated: datetime


class GroupSessionResponse(BaseModel):
    id: int
    group_name: str
    join_code: str
    leader_id: str
    max_radius_meters: float
    members: List[GroupMemberStatus]
    is_active: bool
    drift_alert_count: int


class CompanionStatus(BaseModel):
    tourist_id: str
    tourist_name: str
    safety_level: str
    last_checkin_time: datetime
    active_group: Optional[str] = None
    is_sos_active: bool
    message: str


class AssistantChatRequest(BaseModel):
    user_id: str
    message: str
    language: str = "en"
    current_latitude: Optional[float] = None
    current_longitude: Optional[float] = None


class AssistantChatResponse(BaseModel):
    reply: str
    language: str
    detected_intent: str
    escalate_to_sos: bool
    suggested_actions: List[str]
    nearby_safe_points: Optional[List[Dict[str, Any]]] = None


class DebriefSubmitRequest(BaseModel):
    emergency_id: int
    user_id: str
    rating: int = Field(ge=1, le=5)
    feedback_text: str
    ai_risk_accuracy_rating: str
    safety_recommendations_helpful: bool = True


class DebriefRecordResponse(BaseModel):
    id: int
    emergency_id: int
    user_id: str
    rating: int
    feedback_text: str
    ai_risk_accuracy_rating: str
    approved_for_training: bool
    created_at: datetime
