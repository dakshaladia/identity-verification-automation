"""Main document processing pipeline"""

import os
import uuid
import time
from pathlib import Path
from typing import Optional

from PIL import Image

from config import Config
from preprocessing import DocumentPreprocessor
from classifier import DocumentClassifier
from extractor import InformationExtractor
from validator import DataValidator
from audit_logger import AuditLogger
from schema import DocumentResult, ProcessingMetadata


class DocumentProcessor:
    """Main pipeline for processing identity documents"""
    
    def __init__(self):
        """Initialize all components"""
        self.preprocessor = DocumentPreprocessor()
        self.classifier = DocumentClassifier()
        self.extractor = InformationExtractor()
        self.validator = DataValidator()
        self.audit_logger = AuditLogger()
    
    def process_document(self, file_path: str) -> Optional[DocumentResult]:
        """
        Process a single document through the entire pipeline
        
        Args:
            file_path: Path to document image file
            
        Returns:
            DocumentResult or None if processing fails
        """
        pipeline_start = time.time()
        
        # Generate document ID
        document_id = f"doc_{uuid.uuid4().hex[:12]}"
        
        print(f"\n{'='*80}")
        print(f"Processing: {Path(file_path).name}")
        print(f"Document ID: {document_id}")
        print(f"{'='*80}")
        
        # Get file metadata
        file_hash = self.preprocessor.get_file_hash(file_path)
        file_size = os.path.getsize(file_path)
        
        # Step 1: Preprocessing
        print("\n[1/5] Preprocessing document...")
        try:
            image, preprocess_metadata = self.preprocessor.load_and_preprocess_image(file_path)
            # print(f"  Original size: {preprocess_metadata['original_size']}")
            # print(f"  ✓ Processed size: {preprocess_metadata['processed_size']}")
            # print(f"  ✓ Steps applied: {', '.join(preprocess_metadata['preprocessing_steps'])}")
        except Exception as e:
            print(f"  Preprocessing failed: {e}")
            return None
        
        # Step 2: Classification
        print("\n[2/5] Classifying document type...")
        try:
            document_type = self.classifier.classify(image)
            print(f"  Document type: {document_type.upper()}")
            
            if document_type == "unknown":
                print(f"  Document type not supported")
                return None
                
        except Exception as e:
            print(f"  Classification failed: {e}")
            return None
        
        # Step 3: Information Extraction
        print("\n[3/5] Extracting information...")
        try:
            extracted_data, confidence_scores, processing_time = self.extractor.extract(
                image, document_type
            )
            
            # Display extracted fields
            print(f"  Extraction completed in {processing_time}ms")
            print(f"\n  Extracted Fields:")
            for field, value in extracted_data.model_dump().items():
                if value is not None:
                    confidence = getattr(confidence_scores, field, None)
                    conf_str = f" (confidence: {confidence:.2%})" if confidence else ""
                    print(f"    - {field}: {value}{conf_str}")
                    
        except Exception as e:
            print(f" Extraction failed: {e}")
            import traceback
            traceback.print_exc()
            return None
        
        # Step 4: Validation
        print("\n[4/5] Validating extracted data...")
        try:
            validation_result = self.validator.validate(
                extracted_data, confidence_scores, document_type
            )
            
            print(f"  Validation status: {validation_result.status.upper()}")
            
            if validation_result.errors:
                print(f"\n  Errors ({len(validation_result.errors)}):")
                for error in validation_result.errors:
                    print(f"    - {error.field}: {error.message}")
            
            if validation_result.warnings:
                print(f"\n  Warnings ({len(validation_result.warnings)}):")
                for warning in validation_result.warnings:
                    print(f"    - {warning.field}: {warning.message}")
                    
        except Exception as e:
            print(f"  Validation failed: {e}")
            import traceback
            traceback.print_exc()
            return None
        
        # Step 5: Create result and audit log
        print("\n[5/5] Creating result and audit log...")
        
        total_processing_time = int((time.time() - pipeline_start) * 1000)
        
        metadata = ProcessingMetadata(
            model_version=Config.FIREWORKS_MODEL,
            prompt_version=self.extractor.prompt_version,
            processing_time_ms=total_processing_time,
            preprocessing_applied=preprocess_metadata['preprocessing_steps']
        )
        
        result = DocumentResult(
            document_id=document_id,
            document_type=document_type,
            extraction_timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            data=extracted_data,
            confidence=confidence_scores,
            validation=validation_result,
            metadata=metadata
        )
        
        # Audit logging
        try:
            event_id = self.audit_logger.log_processing_event(
                document_id=document_id,
                event_type="extraction_complete",
                input_metadata={
                    "file_path": file_path,
                    "file_hash": file_hash,
                    "file_size_bytes": file_size,
                    "format": preprocess_metadata['original_format'],
                    "dimensions": {
                        "width": preprocess_metadata['original_size'][0],
                        "height": preprocess_metadata['original_size'][1]
                    }
                },
                processing_metadata={
                    "model_version": metadata.model_version,
                    "prompt_version": metadata.prompt_version,
                    "duration_ms": metadata.processing_time_ms,
                    "preprocessing_applied": metadata.preprocessing_applied
                },
                extraction_results={
                    "document_type": document_type,
                    "fields_extracted": extracted_data.model_dump(),
                    "confidence_scores": confidence_scores.model_dump()
                },
                validation_results=validation_result.model_dump(),
                system_events={
                    "api_calls": 2,  # Classification + Extraction
                    "retries": 0,
                    "errors": []
                },
                original_filename=Path(file_path).name
            )
            print(f"  Audit log created: {event_id}")
        except Exception as e:
            print(f"  Audit logging failed: {e}")
        
        print(f"\n{'='*80}")
        print(f"Processing complete! Total time: {total_processing_time}ms")
        print(f"{'='*80}\n")
        
        return result

