"""Information extraction module using Fireworks AI"""

import json
import time
from typing import Dict, Literal
from openai import OpenAI
from PIL import Image

from config import Config
from preprocessing import DocumentPreprocessor
from schema import ExtractedData, ConfidenceScores, Address


class InformationExtractor:
    """Extracts structured information from identity documents"""
    
    def __init__(self):
        if not Config.FIREWORKS_API_KEY:
            raise ValueError("FIREWORKS_API_KEY not set")
        
        self.client = OpenAI(
            base_url=Config.FIREWORKS_BASE_URL,
            api_key=Config.FIREWORKS_API_KEY,
        )
        self.prompt_version = "v1.0"
    
    def get_extraction_prompt(self, document_type: Literal["passport", "drivers_license"]) -> str:
        """Get the extraction prompt based on document type"""
        
        base_prompt = """You are an identity verification system for a financial services institution.

Analyze the provided identity document image and extract the following fields according to the document type.

"""
        
        if document_type == "passport":
            fields_prompt = """For PASSPORT documents, extract:
- full_name: Passports show "Surname" and "Given name" separately. Combine them as "Given name + Surname" (Given name FIRST, then Surname).
- date_of_birth: Date of birth in YYYY-MM-DD format
- passport_number: Passport number
- nationality: Nationality code or name
- issuing_country: ISO country code (2 letters) or country name
- issuing_authority: Name of issuing authority
- expiry_date: Expiration date in YYYY-MM-DD format
- issue_date: Issue date in YYYY-MM-DD format (if visible)
- place_of_birth: Place of birth (if visible)
- mrz: Machine Readable Zone - TWO lines of text at the bottom of passport page. Extract BOTH lines exactly as shown, separated by a newline. Format: Line 1 starts with P< followed by country code and name. Line 2 contains passport number and dates. Use < symbols exactly as shown. If not visible or unclear, use null.
- document_number: Same as passport_number
"""
        else:  # drivers_license
            fields_prompt = """For DRIVER'S LICENSE documents, extract:
- full_name: Complete legal name exactly as shown
- date_of_birth: Convert from MM/DD/YYYY to YYYY-MM-DD. Example: 01/07/2005 means January 7, 2005, output as 2005-01-07
- license_number: Driver's license number (also called DLN)
- address: Full address as a JSON object with street, city, state, zip_code fields (ONLY if visible, null otherwise)
- issuing_state: US state or equivalent jurisdiction
- issuing_country: Country code or name
- issuing_authority: Name of issuing authority or DMV (ONLY if explicitly visible)
- expiry_date: Convert from MM/DD/YYYY to YYYY-MM-DD. Example: 01/08/2026 means January 8, 2026, output as 2026-01-08
- issue_date: Convert from MM/DD/YYYY to YYYY-MM-DD. Example: 01/07/2022 means January 7, 2022, output as 2022-01-07
- license_class: License class/type (letter like C, B, A - ONLY if visible, null otherwise)
- height: Height exactly as shown (ONLY if visible, null otherwise)
- weight: Weight exactly as shown (ONLY if visible, null otherwise. If it says "NONE", use null)
- sex: Sex (M for male, F for female - ONLY if visible, null otherwise)
- eye_color: Eye color abbreviation exactly as shown (like BLU, BRO, GRN - ONLY if visible, null otherwise)
- hair_color: Hair color abbreviation exactly as shown (like BRO, BLK, BLN - look for "Hair:" label - ONLY if visible, null otherwise)
- restrictions: Restrictions code/text exactly as shown (look for "Restr:" label - ONLY if visible, null otherwise)
- dups: DUPS number ONLY if explicitly visible (like "DUPS: 00" or just "00" in DUPS field). If not visible, use null. DO NOT assume "00" as default.
- dd_number: DD number (long numeric sequence, typically 13-25 digits). Extract ONLY the numbers, do NOT include the letters "DD". Example: if you see "5 DD 12345678901234567890", extract only "12345678901234567890". If not visible or unclear, use null.
- document_number: Same as license_number
"""
        
        rules = """
CRITICAL RULES - READ CAREFULLY:

1. Return ONLY valid JSON matching the exact schema below
2. ABSOLUTELY NO HALLUCINATION OR GUESSING:
   - If a field is not clearly visible, use null
   - Do NOT use default values (like "00" for DUPS)
   - Do NOT make assumptions about missing data
   - Do NOT infer information from context
   - Extract ONLY what you can see with certainty
3. PASSPORT NAME ORDERING:
   - Passports display "Surname" (family name) and "Given name" (first name) separately
   - You MUST combine them as: Given name + Surname (Given name FIRST)
   - Example: Surname: "FRANKLIN" + Given name: "BENJAMIN" → Output: "BENJAMIN FRANKLIN"
   - DO NOT output as "FRANKLIN BENJAMIN"
3a. PASSPORT MRZ (Machine Readable Zone) EXTRACTION:
   - MRZ is located at the BOTTOM of the passport page
   - It consists of TWO lines of alphanumeric characters with < symbols
   - Extract BOTH lines exactly as they appear
   - Separate the two lines with a newline character (\\n)
   - Do NOT modify, truncate, or guess the MRZ content
   - Example format: "P<USADOE<<JOHN<<<<<<<<<<<<<<<<<<<<<<<<<<<\\n1234567890USA7001011M2501017<<<<<<<<<<<<<<02"
   - If MRZ is not clearly visible or readable, use null
4. DATE CONVERSION FOR US DRIVER'S LICENSES:
   - US Driver's Licenses use MM/DD/YYYY format where MM=Month, DD=Day, YYYY=Year
   - You MUST convert to YYYY-MM-DD format
   - DO NOT swap month and day positions!
   - Examples:
     * 01/07/2005 (January 7, 2005) → 2005-01-07 (NOT 2005-07-01)
     * 01/08/2026 (January 8, 2026) → 2026-01-08 (NOT 2026-08-01)
   - The FIRST number (before first /) is ALWAYS the MONTH
   - The SECOND number (between /) is ALWAYS the DAY
5. DD NUMBER EXTRACTION:
   - DD numbers are long numeric sequences (13-25 digits)
   - Extract ONLY the numbers, NOT the letters "DD"
   - Example: "5 DD 12345678901234567890" → extract "12345678901234567890"
   - If you cannot clearly see a long DD number sequence, use null
6. DUPS FIELD:
   - ONLY extract if explicitly labeled as DUPS (like "DUPS: 00")
   - Do NOT assume "00" as default - use null if not visible
7. For addresses, create a proper JSON object with street, city, state, zip_code fields
8. Extract text exactly as it appears - do not add or remove punctuation
9. Sex should be M or F only (not male/female)
10. If document quality is too poor to read a field clearly, use null

Return your response as a JSON object with this structure:
{
  "full_name": "string or null",
  "date_of_birth": "YYYY-MM-DD or null",
  "document_number": "string or null",
  "issuing_country": "string or null",
  "issuing_authority": "string or null",
  "expiry_date": "YYYY-MM-DD or null",
  "issue_date": "YYYY-MM-DD or null",
"""
        
        if document_type == "passport":
            schema_end = """  "passport_number": "string or null",
  "nationality": "string or null",
  "place_of_birth": "string or null",
  "mrz": "string with TWO lines separated by \\n (newline) or null",
  "confidence_scores": {
    "full_name": 0.0-1.0,
    "date_of_birth": 0.0-1.0,
    "document_number": 0.0-1.0,
    "nationality": 0.0-1.0,
    "expiry_date": 0.0-1.0,
    "issuing_country": 0.0-1.0
  }
}

REMEMBER: MRZ must include BOTH lines from the bottom of the passport, separated by a newline character (\\n).
Respond with ONLY the JSON object, no additional text."""
        else:
            schema_end = """  "license_number": "string or null",
  "address": {"street": "string or null", "city": "string or null", "state": "string or null", "zip_code": "string or null"} or null,
  "issuing_state": "string or null",
  "license_class": "string or null",
  "height": "string or null",
  "weight": "string or null",
  "sex": "M or F or null",
  "eye_color": "string or null",
  "hair_color": "string or null",
  "restrictions": "string or null",
  "dups": "string or null",
  "dd_number": "string or null",
  "confidence_scores": {
    "full_name": 0.0-1.0,
    "date_of_birth": 0.0-1.0,
    "document_number": 0.0-1.0,
    "expiry_date": 0.0-1.0,
    "issuing_country": 0.0-1.0,
    "address": 0.0-1.0
  }
}

Respond with ONLY the JSON object, no additional text."""
        
        return base_prompt + fields_prompt + rules + schema_end
    
    def extract(
        self, 
        image: Image.Image, 
        document_type: Literal["passport", "drivers_license"]
    ) -> tuple[ExtractedData, ConfidenceScores, int]:
        """
        Extract information from document
        
        Returns:
            Tuple of (extracted_data, confidence_scores, processing_time_ms)
        """
        start_time = time.time()
        
        # Convert image to data URL
        image_url = DocumentPreprocessor.image_to_data_url(image)
        
        # Get extraction prompt
        prompt = self.get_extraction_prompt(document_type)
        
        try:
            response = self.client.chat.completions.create(
                model=Config.FIREWORKS_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {"url": image_url}
                            }
                        ]
                    }
                ],
                temperature=Config.MODEL_TEMPERATURE,
                max_tokens=Config.MAX_TOKENS,
            )
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # Parse response
            content = response.choices[0].message.content.strip()
            
            # Try to extract JSON from response
            # Sometimes models wrap JSON in markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            # Parse JSON
            data = json.loads(content)
            
            # Extract confidence scores
            confidence_data = data.pop("confidence_scores", {})
            
            # Handle address field for driver's license
            if document_type == "drivers_license" and data.get("address"):
                addr_data = data["address"]
                if isinstance(addr_data, dict):
                    data["address"] = Address(**addr_data)
            
            # Create models
            extracted_data = ExtractedData(**data)
            confidence_scores = ConfidenceScores(**confidence_data)
            
            return extracted_data, confidence_scores, processing_time
            
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {e}")
            print(f"Response content: {content}")
            # Return empty data with zero confidence
            return ExtractedData(), ConfidenceScores(), int((time.time() - start_time) * 1000)
        
        except Exception as e:
            print(f"Extraction error: {e}")
            return ExtractedData(), ConfidenceScores(), int((time.time() - start_time) * 1000)

