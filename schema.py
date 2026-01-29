"""Data models/schemas for KYC Identity Verification System

Defines Pydantic models for:
- Extracted document data
- Validation results
- Processing metadata
- Audit log entries

All models use Optional fields to handle missing or unextractable data.
"""

from typing import Dict, List, Optional, Literal
from pydantic import BaseModel, Field


class Address(BaseModel):
    """Structured address model for driver's license
    
    All fields are optional as address may not be visible on all licenses.
    """
    street: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None


class ExtractedData(BaseModel):
    """Extracted data from identity document
    
    Contains all possible fields from both passport and driver's license.
    Fields not applicable to a document type will be null.
    """
    # Common fields (both passport and driver's license)
    full_name: Optional[str] = None
    date_of_birth: Optional[str] = None  # Format: YYYY-MM-DD
    document_number: Optional[str] = None
    issuing_country: Optional[str] = None
    issuing_authority: Optional[str] = None
    expiry_date: Optional[str] = None  # Format: YYYY-MM-DD
    issue_date: Optional[str] = None  # Format: YYYY-MM-DD
    
    # Passport-specific fields
    passport_number: Optional[str] = None
    nationality: Optional[str] = None
    mrz: Optional[str] = None  # Machine Readable Zone
    place_of_birth: Optional[str] = None
    
    # Driver's license-specific fields
    license_number: Optional[str] = None
    address: Optional[Address] = None
    issuing_state: Optional[str] = None
    license_class: Optional[str] = None  # e.g., "C", "B"
    height: Optional[str] = None
    weight: Optional[str] = None
    sex: Optional[str] = None  # "M" or "F"
    eye_color: Optional[str] = None  # e.g., "BLU", "BRO"
    hair_color: Optional[str] = None  # e.g., "BRO", "BLK"
    restrictions: Optional[str] = None  # License restrictions
    dups: Optional[str] = None  # Driver's Unique Permit Sequence
    dd_number: Optional[str] = None  # Document discriminator number


class ConfidenceScores(BaseModel):
    """Confidence scores (0.0-1.0) for critical extracted fields
    
    Only key fields have confidence scores to avoid overwhelming output.
    """
    full_name: Optional[float] = None
    date_of_birth: Optional[float] = None
    document_number: Optional[float] = None
    issuing_country: Optional[float] = None
    issuing_authority: Optional[float] = None
    expiry_date: Optional[float] = None
    nationality: Optional[float] = None
    address: Optional[float] = None


class ValidationIssue(BaseModel):
    """Individual validation warning or error
    
    Used to report specific issues found during validation.
    """
    field: str  # Field name with the issue
    message: str  # Human-readable description
    severity: Literal["warning", "error"]  # Issue severity level


class ValidationResult(BaseModel):
    """Complete validation result for extracted data
    
    Includes overall status and lists of specific warnings/errors.
    """
    status: Literal["passed", "failed", "warning"]  # Overall validation status
    warnings: List[ValidationIssue] = Field(default_factory=list)
    errors: List[ValidationIssue] = Field(default_factory=list)
    rules_applied: List[str] = Field(default_factory=list)  # Validation rules applied


class ProcessingMetadata(BaseModel):
    """Metadata about the processing pipeline execution"""
    model_version: str  # Fireworks AI model used
    prompt_version: str  # Prompt version for reproducibility
    processing_time_ms: int  # Total processing time in milliseconds
    preprocessing_applied: List[str] = Field(default_factory=list)  # Preprocessing steps


class DocumentResult(BaseModel):
    """Complete document processing result
    
    Combines all data, scores, validation, and metadata into single response.
    """
    document_id: str  # Unique document identifier
    document_type: Literal["passport", "drivers_license", "unknown"]
    extraction_timestamp: str  # ISO 8601 timestamp
    data: ExtractedData
    confidence: ConfidenceScores
    validation: ValidationResult
    metadata: ProcessingMetadata


class AuditLogEntry(BaseModel):
    """Audit log entry for regulatory compliance
    
    Comprehensive record of document processing event including all inputs,
    outputs, and system events.
    """
    event_id: str  # Unique event identifier
    document_id: str  # Associated document ID
    timestamp: str  # ISO 8601 timestamp
    event_type: str  # Type of event (e.g., "extraction_complete")
    input_metadata: Dict  # Original document metadata
    processing_metadata: Dict  # Processing details
    extraction_results: Dict  # Extracted data and confidence
    validation_results: Dict  # Validation status and issues
    system_events: Dict  # API calls, retries, errors
