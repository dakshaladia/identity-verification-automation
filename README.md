# KYC Identity Verification System

End-to-end identity verification (KYC) Proof-of-Value system using Fireworks AI for document understanding and information extraction.

## Overview

This system processes identity documents (passports and driver's licenses) to extract structured information for KYC compliance. It implements the architecture described in `DESIGN.md`.

## Features

- **Document Classification**: Automatically identifies passport vs driver's license
- **Information Extraction**: Extracts structured data using Fireworks AI vision models
- **Validation**: Validates extracted data with business rules
- **Audit Logging**: Complete audit trail for regulatory compliance
- **Multiple Document Support**: Handles various document formats and qualities

## Installation

### Prerequisites

- Python 3.8+
- Fireworks AI API key

### Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Set your Fireworks API key:

```bash
export FIREWORKS_API_KEY='your_api_key_here'
```

## Usage

### Process Sample Documents

Place your identity document images in the `inputs/` directory and run:

```bash
python process_documents.py
```

The script will:
1. Find all image files in the `inputs/` directory
2. Process each document through the pipeline
3. Save structured results to `outputs/`
4. Create audit logs in `audit_logs/`

### Output Structure

Results are saved as JSON files with the following structure:

```json
{
  "document_id": "doc_abc123xyz",
  "document_type": "passport",
  "extraction_timestamp": "2024-01-15T10:30:45Z",
  "data": {
    "full_name": "Jane Marie Doe",
    "date_of_birth": "1990-04-12",
    "document_number": "A12345678",
    ...
  },
  "confidence": {
    "full_name": 0.98,
    "date_of_birth": 0.95,
    ...
  },
  "validation": {
    "status": "passed",
    "warnings": [],
    "errors": []
  },
  "metadata": {
    "model_version": "...",
    "processing_time_ms": 1250
  }
}
```

## System Components

### Core Modules

- **`config.py`**: System configuration and constants
- **`schema.py`**: Pydantic data models for type safety
- **`preprocessing.py`**: Image preprocessing and normalization
- **`classifier.py`**: Document type classification
- **`extractor.py`**: Information extraction using Fireworks AI
- **`validator.py`**: Data validation and business rules
- **`audit_logger.py`**: Audit logging for compliance
- **`pipeline.py`**: Main processing pipeline orchestration

### Processing Pipeline

1. **Preprocessing**: Load, normalize, and standardize image
2. **Classification**: Identify document type (passport/license)
3. **Extraction**: Extract structured information using Fireworks AI
4. **Validation**: Apply business rules and confidence checks
5. **Audit Logging**: Create compliance audit trail

## Configuration

Key configuration options in `config.py`:

- **Model Settings**: Fireworks model selection and parameters
- **Validation Thresholds**: Confidence thresholds for routing
- **Image Processing**: Size limits and standardization settings
- **Retry Logic**: API timeout and retry configuration

## Supported Documents

### Passports
- International travel documents
- Extracts: name, DOB, passport number, nationality, expiry, etc.

### Driver's Licenses
- US and international driving licenses
- Extracts: name, DOB, license number, address, expiry, etc.

## Validation Rules

The system applies multiple validation rules:

- **Required Fields**: Ensures critical fields are present
- **Date Format**: Validates ISO 8601 date format (YYYY-MM-DD)
- **Expiry Checks**: Flags expired or soon-to-expire documents
- **Confidence Thresholds**: Routes low-confidence extractions for review
- **Logical Consistency**: Cross-field validation

## Audit & Compliance

All processing events are logged with:
- Input metadata (file hash, size, format)
- Processing details (model version, duration)
- Extraction results (fields and confidence scores)
- Validation outcomes (status, warnings, errors)
- System events (API calls, retries, errors)

Audit logs support:
- Regulatory compliance requirements
- Debugging and troubleshooting
- Performance monitoring
- Quality assurance

## Error Handling

The system handles various failure modes:
- Unsupported document types
- Poor image quality
- API timeouts and rate limits
- Invalid or missing data
- Confidence threshold routing

## Design Principles

Based on the design document (`DESIGN.md`):

1. **Stateless Architecture**: Horizontally scalable components
2. **Fail-Fast**: Early validation and error detection
3. **Observability**: Comprehensive logging at each stage
4. **Extensibility**: Modular design for new document types
5. **Compliance-First**: Audit trail and regulatory requirements

## Performance

Target metrics:
- **Processing Time**: < 5 seconds per document (p95)
- **Classification Accuracy**: > 98%
- **Field Extraction Accuracy**: > 95% for critical fields
- **System Capacity**: 100+ documents per minute with scaling

## Limitations (PoV Scope)

This PoV focuses on information extraction. It does NOT include:
- Fraud detection or tamper detection
- Face matching or biometric verification
- Real-time processing requirements
- Production-grade UI
- Multi-language support

## Future Enhancements

Post-PoV improvements:
- Additional document types (national ID, residence permit)
- Multi-language field extraction
- Advanced fraud detection integration
- Real-time processing optimization
- Production UI and dashboard

## Troubleshooting

### Common Issues

**API Key Error**
```
Configuration error: FIREWORKS_API_KEY environment variable is not set
```
Solution: Set the environment variable with your Fireworks API key

**No Images Found**
```
No image files found in 'inputs'
```
Solution: Ensure image files (.jpg, .jpeg, .png) are in the inputs/ directory

**Low Confidence Warnings**
Solution: Check image quality - ensure documents are clear, well-lit, and properly oriented

## License

This is a Proof-of-Value implementation for demonstration purposes.

## References

- Design Document: `DESIGN.md`
- Fireworks AI: https://fireworks.ai

