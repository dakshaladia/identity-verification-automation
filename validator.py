"""Validation module for extracted data"""

from datetime import datetime, timedelta
from typing import List
import re

from config import Config
from schema import ExtractedData, ConfidenceScores, ValidationResult, ValidationIssue


class DataValidator:
    """Validates extracted identity document data"""
    
    def __init__(self):
        self.rules_applied = []
    
    def validate(
        self, 
        data: ExtractedData, 
        confidence: ConfidenceScores,
        document_type: str
    ) -> ValidationResult:
        """
        Validate extracted data
        
        Returns:
            ValidationResult with status, warnings, and errors
        """
        self.rules_applied = []
        warnings = []
        errors = []
        
        # 1. Required fields validation
        required_fields = self._validate_required_fields(data, document_type)
        errors.extend(required_fields)
        self.rules_applied.append("required_fields_check")
        
        # 2. Date format validation
        date_errors = self._validate_dates(data)
        errors.extend(date_errors)
        self.rules_applied.append("date_format_check")
        
        # 3. Expiry date checks
        expiry_warnings = self._validate_expiry_date(data)
        warnings.extend(expiry_warnings)
        self.rules_applied.append("expiry_date_future_check")
        
        # 4. Document number validation
        doc_num_errors = self._validate_document_number(data, document_type)
        errors.extend(doc_num_errors)
        self.rules_applied.append("document_number_format_check")
        
        # 5. Confidence threshold checks
        conf_warnings = self._validate_confidence_scores(confidence)
        warnings.extend(conf_warnings)
        self.rules_applied.append("confidence_threshold_check")
        
        # 6. Logical consistency checks
        logic_warnings = self._validate_logical_consistency(data)
        warnings.extend(logic_warnings)
        self.rules_applied.append("logical_consistency_check")
        
        # Determine overall status
        if errors:
            status = "failed"
        elif warnings:
            status = "warning"
        else:
            status = "passed"
        
        return ValidationResult(
            status=status,
            warnings=warnings,
            errors=errors,
            rules_applied=self.rules_applied
        )
    
    def _validate_required_fields(self, data: ExtractedData, document_type: str) -> List[ValidationIssue]:
        """Validate that required fields are present"""
        errors = []
        
        if document_type == "passport":
            required = ["full_name", "date_of_birth", "passport_number", "nationality", "expiry_date"]
        else:  # drivers_license
            required = ["full_name", "date_of_birth", "license_number", "expiry_date"]
        
        for field in required:
            value = getattr(data, field, None)
            if not value:
                errors.append(ValidationIssue(
                    field=field,
                    message=f"Required field '{field}' is missing or null",
                    severity="error"
                ))
        
        return errors
    
    def _validate_dates(self, data: ExtractedData) -> List[ValidationIssue]:
        """Validate date formats and values"""
        errors = []
        date_fields = ["date_of_birth", "expiry_date", "issue_date"]
        
        date_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}$')
        
        for field in date_fields:
            value = getattr(data, field, None)
            if value:
                # Check format
                if not date_pattern.match(value):
                    errors.append(ValidationIssue(
                        field=field,
                        message=f"Date format invalid for '{field}'. Expected YYYY-MM-DD, got '{value}'",
                        severity="error"
                    ))
                else:
                    # Try to parse date
                    try:
                        date_obj = datetime.strptime(value, "%Y-%m-%d")
                        
                        # Check if date is reasonable
                        if field == "date_of_birth":
                            # DOB should not be in the future
                            if date_obj > datetime.now():
                                errors.append(ValidationIssue(
                                    field=field,
                                    message="Date of birth cannot be in the future",
                                    severity="error"
                                ))
                            # DOB should be at least 16 years ago for driver's license
                            min_age_date = datetime.now() - timedelta(days=16*365)
                            if date_obj > min_age_date and hasattr(data, 'license_number') and data.license_number:
                                errors.append(ValidationIssue(
                                    field=field,
                                    message="Age appears too young for driver's license (< 16 years)",
                                    severity="error"
                                ))
                    except ValueError:
                        errors.append(ValidationIssue(
                            field=field,
                            message=f"Invalid date value for '{field}': '{value}'",
                            severity="error"
                        ))
        
        return errors
    
    def _validate_expiry_date(self, data: ExtractedData) -> List[ValidationIssue]:
        """Validate expiry date is in the future"""
        warnings = []
        
        if data.expiry_date:
            try:
                expiry = datetime.strptime(data.expiry_date, "%Y-%m-%d")
                now = datetime.now()
                
                if expiry < now:
                    warnings.append(ValidationIssue(
                        field="expiry_date",
                        message="Document has expired",
                        severity="error"  # Actually an error for expired docs
                    ))
                elif expiry < now + timedelta(days=Config.EXPIRY_WARNING_DAYS):
                    days_until_expiry = (expiry - now).days
                    warnings.append(ValidationIssue(
                        field="expiry_date",
                        message=f"Document expires in {days_until_expiry} days",
                        severity="warning"
                    ))
            except ValueError:
                pass  # Already handled in date format validation
        
        return warnings
    
    def _validate_document_number(self, data: ExtractedData, document_type: str) -> List[ValidationIssue]:
        """Validate document number format"""
        errors = []
        
        if document_type == "passport":
            doc_num = data.passport_number or data.document_number
            field_name = "passport_number"
        else:
            doc_num = data.license_number or data.document_number
            field_name = "license_number"
        
        if doc_num:
            # Length check (typical range: 6-15 characters)
            if len(doc_num) < 6 or len(doc_num) > 15:
                errors.append(ValidationIssue(
                    field=field_name,
                    message=f"Document number length unusual: {len(doc_num)} characters",
                    severity="warning"  # Warning, not error, as formats vary
                ))
        
        return errors
    
    def _validate_confidence_scores(self, confidence: ConfidenceScores) -> List[ValidationIssue]:
        """Validate confidence scores meet thresholds"""
        warnings = []
        
        critical_fields = ["full_name", "date_of_birth", "document_number"]
        
        for field in critical_fields:
            score = getattr(confidence, field, None)
            if score is not None:
                if score < Config.MIN_CONFIDENCE_THRESHOLD:
                    warnings.append(ValidationIssue(
                        field=field,
                        message=f"Low confidence score for '{field}': {score:.2f}",
                        severity="warning"
                    ))
        
        return warnings
    
    def _validate_logical_consistency(self, data: ExtractedData) -> List[ValidationIssue]:
        """Validate logical consistency across fields"""
        warnings = []
        
        # Check issue date vs expiry date
        if data.issue_date and data.expiry_date:
            try:
                issue = datetime.strptime(data.issue_date, "%Y-%m-%d")
                expiry = datetime.strptime(data.expiry_date, "%Y-%m-%d")
                
                if issue >= expiry:
                    warnings.append(ValidationIssue(
                        field="issue_date",
                        message="Issue date is not before expiry date",
                        severity="warning"
                    ))
            except ValueError:
                pass
        
        return warnings

