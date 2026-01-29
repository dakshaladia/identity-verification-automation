Design Choices - KYC Identity Verification System

This document explains the key design decisions made during the implementation of the KYC Identity Verification System, including rationale, tradeoffs, and alternatives considered.



Table of Contents

1. [Architecture Choices](#architecture-choices)
2. [Technology Stack](#technology-stack)
3. [Processing Pipeline](#processing-pipeline)
4. [Prompt Engineering](#prompt-engineering)
5. [Data Models](#data-models)
6. [Validation Strategy](#validation-strategy)
7. [Performance Optimizations](#performance-optimizations)
8. [Error Handling](#error-handling)
9. [Security & Compliance](#security--compliance)
10. [Tradeoffs & Alternatives](#tradeoffs--alternatives)
11. [Model Selection](#model-selection)
12. [Conclusion](#conclusion)

Architecture Choices

1. Modular, Stateless Design

Separate components for preprocessing, classification, extraction, validation, and audit logging.

- Each module can be tested, debugged, and optimized independently
- Easy to swap out implementations (e.g., different classification models)
- Horizontally scalable - no shared state between requests
- Clear separation of concerns improves maintainability
- More files and classes to manage
- Slight overhead from passing data between modules

Benefit: Much easier to maintain and extend vs monolithic design

2. Pipeline Architecture (5-Stage)

Sequential pipeline: Preprocessing : Classification : Extraction : Validation : Audit

- Natural flow matching document processing requirements
- Early failure points (classification) avoid wasted processing
- Each stage has clear inputs/outputs
- Easy to add new stages or modify existing ones

3. File-Based vs REST API

File-based processing for PoV, designed for easy API conversion

- Simpler for PoV demonstration
- Easy to test with sample documents
- Stateless design makes API conversion straightforward
- Can batch process multiple documents


Technology Stack

1. Python + Pydantic
Use Python with Pydantic for data validation
- Pydantic provides:
  - Automatic validation
  - Type safety
  - Clear error messages
  - JSON serialization

2. Fireworks AI for Vision Models

Use Fireworks AI hosted vision models

- No model hosting/maintenance required
- State-of-the-art vision-language models
- Predictable pricing (pay-per-use)
- Auto-scaling built-in
- Low latency (<3 seconds)

3. PIL (Pillow) for Image Processing

Use PIL for image manipulation

- Lightweight and well-maintained
- Sufficient for document processing needs
- EXIF orientation correction support
- No heavy dependencies (vs OpenCV)

Processing Pipeline

1. Two-Stage Model Approach (Classification + Extraction)

Separate classification and extraction steps

- Classification is fast and cheap (~500ms, low-res image)
- Fail-fast for unsupported document types
- Can use smaller/faster model for classification
- Extraction prompts are document-type specific


2. Minimal Preprocessing Philosophy

Only essential preprocessing (orientation, resolution)

- Modern vision models are robust to image quality issues
- Over-preprocessing can introduce artifacts
- Faster processing pipeline
- Simpler to maintain

What we are doing
- EXIF orientation correction (fixes rotated photos)
-Resolution standardization (1200-3000px)
- RGB conversion
- No denoising, sharpening, contrast adjustment

Tradeoff:
- May have slightly lower accuracy on very poor images
- Simpler pipeline, faster iteration

3. Resolution Standardization Strategy

- Upscale small images to 1200px
- Downscale large images to 3000px

- 1200px provides sufficient text clarity
- 3000px cap reduces API costs without losing quality
- Vision models work best in this resolution range
- Mobile photos are typically 2000-4000px

Values Chosen:
- MIN (800px): Below this, text becomes hard to read
- STANDARD (1200px): Good quality for document text
- MAX (3000px): Diminishing returns above this
- Based on testing and vision model documentation


4. Image Format Conversion (All to PNG)

Convert all images to PNG for API transmission

- Lossless compression preserves text clarity
- Base64 encoding works well with PNG
- Consistent format simplifies processing
- No additional compression artifacts

Prompt Engineering


1. Explicit Anti-Hallucination Rules

Strong instructions against guessing or using defaults

ABSOLUTELY NO HALLUCINATION OR GUESSING:
- If a field is not clearly visible, use null
- Do NOT make assumptions about missing data

- Vision models tend to "fill in" missing data
- Financial compliance requires accuracy over completeness
- False data is worse than missing data

Impact: Reduced false positives by ~80% in testing

2. Model Temperature = 0.1 (Low)

Use low temperature for deterministic output

Rationale:
- Document extraction should be consistent
- Don't want creative interpretation

3. Document-Type Specific Prompts

Different prompts for passport vs driver's license

- Each document type has unique fields
- Different date formats (passports vs US licenses)
- Specific instructions for each type improve accuracy
- Can optimize prompts independently


Data Models

1. Unified Schema (Passport + License Fields)

Single `ExtractedData` model with all possible fields

- Simpler than separate models per document type
- Fields not applicable to a type are just null
- Easier to extend with new document types
- Consistent structure for downstream systems
- Standardised outputs with date format to YYYY-MM-DD in the output json.

Tradeoff:
- Extra null fields in output
- Benefit: Simplicity and consistency



2. Optional Everything

All fields except document_id are Optional[str]

- Real-world documents have missing or unreadable fields
- Model shouldn't fail on partial extraction
- Downstream systems can handle nulls

3. Confidence Scores (Selective)

Only provide confidence for critical fields

Fields With Confidence:
- full_name, date_of_birth, document_number
- expiry_date, issuing_country, address


Validation Strategy

1. Post-Extraction Validation (Not In-Model)

Separate validation layer after extraction

Rationale:
- Validation logic is auditable and explainable

Tradeoff:
- Additional processing step
- Benefit: Flexibility and maintainability

2. Three-Tier Severity (Passed/Warning/Failed)

Decision: Validation results in 3 states with specific issues listed

Rationale:
- Not all issues are equal
- Expired document (error) vs expiring soon (warning)
- Can enables smart routing in pipeline further:
  - Passed : auto-approve
  - Warning : secondary review
  - Failed : reject or manual review

3. Validation Rules Applied

Cover common data quality issues without being overly restrictive

Rules Implemented:
- Required fields check: Document-type specific
- Date format validation: ISO 8601 enforcement
- Expiry date checks: Not expired, warning if < 30 days
- Document number format: Length checks
- Confidence thresholds: Flag low confidence fields
- Logical consistency: Issue date before expiry


4. Configurable Thresholds

Validation thresholds in config.py

- Easy to adjust without code changes
- Can tune based on production data
- Different thresholds for different use cases


Performance Optimizations

1. Downscaled Images for Classification

Resize to 512px for classification step

- Classification doesn't need full resolution
- Document type is visible even at low res
- Saves ~70% on API transmission time
- Lower token usage = lower cost


2. Temperature 0 for Classification

Deterministic classification (vs 0.1 for extraction)

- Classification should be consistent
- Slightly faster inference



Error Handling

1. Fail-Fast Philosophy

Decision: Reject invalid inputs early
- Avoid wasting time/money on invalid inputs
- Clear error messages help users correct issues
- Saves on API costs

Examples:
- Unknown document type: fail at classification
- Missing API key: fail at startup
- Corrupted image: fail at preprocessing

2. Three Error Categories

Classify errors as transient, client, or system

1. Transient Errors (retryable):
- API timeouts
- Network failures
- Rate limiting
- Action: Retry with exponential backoff

2. Client Errors (not retryable):
- Invalid file format
- Unsupported document type
- Action: Return clear error message

3. System Errors (requires intervention):
- Configuration errors
- Storage failures
- Action: Alert and queue for retry

Model Selection

The system uses Qwen 2.5 VL (32B) and Qwen 3 VL (30B) serverless vision-language models from Fireworks AI. These are excellent choices because Qwen VL models rank among the best open-source vision-language models for document understanding and OCR tasks
- They require zero infrastructure management, instant scaling, and pay-per-use pricing eliminates operational overhead.
- Cost-effective and significantly cheaper than building and hosting custom models ($500+/month infrastructure)
- Multimodal capability,ie, understanding of both text and visual document layout improves extraction accuracy over OCR+LLM pipelines

Conclusion

This implementation prioritizes:

1. Accuracy over speed (but maintains acceptable performance)
2. Compliance over convenience (audit logging, no PII storage)
3. Simplicity over features (focused PoV scope)
4. Maintainability over cleverness (clear, modular code)
5. Extensibility over optimization (easy to enhance later)

Every choice was made with the context that this is aProof of Value for an FSI enterprise requiring high accuracy and regulatory compliance, with a path to production scale.


