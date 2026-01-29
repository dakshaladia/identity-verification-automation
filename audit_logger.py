"""Audit logging module for regulatory compliance

Maintains immutable append-only logs of all document processing events
for regulatory compliance and audit trails.
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from config import Config
from schema import AuditLogEntry


class AuditLogger:
    """Handles audit logging for regulatory compliance
    
    Creates and maintains append-only audit logs for each processed document.
    Each document gets its own log file for easy retrieval.
    """
    
    def __init__(self):
        """Initialize audit logger and ensure log directory exists"""
        self.log_dir = Path(Config.AUDIT_LOG_DIR)
        self.log_dir.mkdir(exist_ok=True)
    
    def log_processing_event(
        self,
        document_id: str,
        event_type: str,
        input_metadata: Dict,
        processing_metadata: Dict,
        extraction_results: Dict,
        validation_results: Dict,
        system_events: Dict,
        original_filename: str = None
    ) -> str:
        """Log a document processing event for audit trail
        
        Creates a comprehensive audit entry including all processing details,
        results, and metadata. Appends to existing log file for the document.
        
        Args:
            document_id: Unique document identifier
            event_type: Type of event (e.g., "extraction_complete")
            input_metadata: Original document metadata (hash, size, format)
            processing_metadata: Processing details (model, duration, steps)
            extraction_results: Extracted fields and confidence scores
            validation_results: Validation status, warnings, errors
            system_events: System-level events (API calls, retries, errors)
            original_filename: Original input filename (optional)
            
        Returns:
            Unique event ID for this log entry
        """
        # Generate unique event ID
        event_id = f"evt_{uuid.uuid4().hex[:12]}"
        timestamp = datetime.utcnow().isoformat() + "Z"
        
        # Create structured log entry
        log_entry = AuditLogEntry(
            event_id=event_id,
            document_id=document_id,
            timestamp=timestamp,
            event_type=event_type,
            input_metadata=input_metadata,
            processing_metadata=processing_metadata,
            extraction_results=extraction_results,
            validation_results=validation_results,
            system_events=system_events
        )
        
        # Create log filename including original filename if provided
        if original_filename:
            # Remove extension from original filename
            base_name = Path(original_filename).stem
            # Clean the filename (replace spaces with underscores, remove special chars)
            base_name = base_name.replace(' ', '_').replace('(', '').replace(')', '')
            log_filename = f"{base_name}_{document_id}.json"
        else:
            log_filename = f"{document_id}.json"
        
        # One log file per document for easy retrieval
        log_file = self.log_dir / log_filename
        
        # Load existing logs if file exists (append-only)
        logs = []
        if log_file.exists():
            with open(log_file, 'r') as f:
                try:
                    logs = json.load(f)
                except json.JSONDecodeError:
                    logs = []  # Start fresh if file is corrupted
        
        # Append new log entry
        logs.append(log_entry.model_dump())
        
        # Write back to file
        with open(log_file, 'w') as f:
            json.dump(logs, f, indent=2)
        
        return event_id
    