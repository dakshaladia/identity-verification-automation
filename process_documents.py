#!/usr/bin/env python3
"""
Main script to process sample identity documents
"""

import os
import sys
import json
from pathlib import Path
from typing import List

from config import Config
from pipeline import DocumentProcessor


def find_document_images(input_dir: str) -> List[str]:
    """Find all image files in the input directory"""
    input_path = Path(input_dir)
    
    if not input_path.exists():
        print(f"Error: Input directory '{input_dir}' does not exist")
        return []
    
    # Supported image extensions
    extensions = {'.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG'}
    
    image_files = []
    for file_path in input_path.iterdir():
        if file_path.suffix in extensions:
            image_files.append(str(file_path))
    
    return sorted(image_files)


def save_result(result, output_dir: str, original_filename: str = None):
    """Save processing result to JSON file with original filename
    
    Args:
        result: DocumentResult object to save
        output_dir: Directory to save the result
        original_filename: Original input filename (optional)
    """
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Create filename including original filename if provided
    if original_filename:
        # Remove extension from original filename
        base_name = Path(original_filename).stem
        # Clean the filename (replace spaces with underscores, remove special chars)
        base_name = base_name.replace(' ', '_').replace('(', '').replace(')', '')
        filename = f"{base_name}_{result.document_id}_result.json"
    else:
        filename = f"{result.document_id}_result.json"
    
    output_file = output_path / filename
    
    # Convert to dict
    result_dict = result.model_dump()
    
    # Remove unwanted fields
    result_dict.pop('metadata', None)
    result_dict.pop('confidence', None)
    
    # Remove rules_applied from validation
    if 'validation' in result_dict and 'rules_applied' in result_dict['validation']:
        result_dict['validation'].pop('rules_applied', None)
    
    # Save cleaned result
    with open(output_file, 'w') as f:
        json.dump(result_dict, f, indent=2)
    
    print(f"Result saved to: {output_file}")


def main():
    """Main processing function"""
    
    print("\n" + "="*80)
    print("KYC Identity Verification System - Document Processing")
    print("="*80)
    
    # Validate configuration
    try:
        Config.validate()
        print(f"\n Configuration validated")
        print(f"  - Model: {Config.FIREWORKS_MODEL}")
        print(f"  - Output directory: {Config.OUTPUT_DIR}")
        print(f"  - Audit log directory: {Config.AUDIT_LOG_DIR}")
    except ValueError as e:
        print(f"\n✗ Configuration error: {e}")
        print("\nPlease set the FIREWORKS_API_KEY environment variable:")
        print("  export FIREWORKS_API_KEY='your_api_key_here'")
        sys.exit(1)
    
    # Find input documents
    input_dir = "inputs"
    print(f"\n Searching for documents in: {input_dir}")
    
    image_files = find_document_images(input_dir)
    
    if not image_files:
        print(f"No image files found in '{input_dir}'")
        sys.exit(1)
    
    print(f"Found {len(image_files)} document(s) to process.")
    # for i, file_path in enumerate(image_files, 1):
    #     print(f"  {i}. {Path(file_path).name}")
    
    # Initialize processor
    print(f"\nInitializing document processor...")
    processor = DocumentProcessor()
    
    # Process each document
    results = []
    successful = 0
    failed = 0
    
    for i, file_path in enumerate(image_files, 1):
        print(f"\n\nProcessing document {i}/{len(image_files)}")
        
        try:
            result = processor.process_document(file_path)
            
            if result:
                results.append(result)
                save_result(result, Config.OUTPUT_DIR, Path(file_path).name)
                successful += 1
            else:
                failed += 1
                
        except Exception as e:
            print(f"\n✗ Unexpected error processing {Path(file_path).name}: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    # Summary
    print("\n" + "="*80)
    print("PROCESSING SUMMARY")
    print("="*80)
    print(f"Total documents: {len(image_files)}")
    print(f"Successfully processed: {successful}")
    print(f"Failed: {failed}")
    
    if results:
        print(f"\nResults saved to: {Config.OUTPUT_DIR}/")
        print(f"Audit logs saved to: {Config.AUDIT_LOG_DIR}/")
        
        # Display summary statistics
        print("\n" + "-"*80)
        print("EXTRACTION SUMMARY")
        print("-"*80)
        
        for result in results:
            print(f"\n{result.document_id} ({result.document_type.upper()}):")
            print(f"  Status: {result.validation.status.upper()}")
            print(f"  Processing time: {result.metadata.processing_time_ms}ms")
            
            # Count extracted fields
            data_dict = result.data.model_dump()
            extracted_count = sum(1 for v in data_dict.values() if v is not None)
            print(f"  Fields extracted: {extracted_count}/{len(data_dict)}")
            
            # Average confidence
            conf_dict = result.confidence.model_dump()
            confidences = [v for v in conf_dict.values() if v is not None]
            if confidences:
                avg_conf = sum(confidences) / len(confidences)
                print(f"  Average confidence: {avg_conf:.2%}")
    
    
    print("Processing complete!")


if __name__ == "__main__":
    main()

