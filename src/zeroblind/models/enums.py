from enum import StrEnum


class Mode(StrEnum):
    DISCOVER = "discover"
    ARCHITECT = "architect"
    DESIGN = "design"
    BUILD = "build"
    TEACH = "teach"
    AUDIT = "audit"
    FIX = "fix"
    OPTIMIZE = "optimize"
    TEST = "test"
    DEPLOY = "deploy"
    REVIEW = "review"


class Specialist(StrEnum):
    ORACLE = "oracle"
    ATLAS = "atlas"
    VISION = "vision"
    SENTINEL = "sentinel"
    VAULT = "vault"
    PULSE = "pulse"
    NEXUS = "nexus"
    GUARDIAN = "guardian"
    MENTOR = "mentor"


class RiskLevel(StrEnum):
    UNKNOWN = "unknown"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class VerificationStatus(StrEnum):
    NOT_VERIFIED = "not_verified"
    PASSED = "passed"
    FAILED = "failed"
    NOT_APPLICABLE = "not_applicable"