"""Document type classification module

Uses Fireworks AI vision model to classify identity documents into:
- Passport
- Driver's License
- Unknown (unsupported types)
"""

from typing import Literal
from openai import OpenAI
from PIL import Image

from config import Config
from preprocessing import DocumentPreprocessor


class DocumentClassifier:
    """Classifies identity documents using Fireworks AI vision model
    
    Uses a lightweight vision model with downscaled images for fast classification.
    """
    
    def __init__(self):
        """Initialize the Fireworks AI client
        
        Raises:
            ValueError: If FIREWORKS_API_KEY is not set
        """
        if not Config.FIREWORKS_API_KEY:
            raise ValueError("FIREWORKS_API_KEY not set")
        
        self.client = OpenAI(
            base_url=Config.FIREWORKS_BASE_URL,
            api_key=Config.FIREWORKS_API_KEY,
        )
    
    def get_classification_prompt(self) -> str:
        """Get the minimal classification prompt for fast inference
        
        Returns:
            String prompt for classification
        """
        return """Classify this document as: PASSPORT, DRIVERS_LICENSE, or UNKNOWN.
Answer with one word only."""
    
    def classify(self, image: Image.Image) -> Literal["passport", "drivers_license", "unknown"]:
        """Classify document type using vision model
        
        Process:
        1. Downscale image to 512px for faster processing
        2. Convert to data URL
        3. Send to Fireworks AI vision model
        4. Parse and normalize response
        
        Args:
            image: PIL Image object of the document
            
        Returns:
            Document type as one of: "passport", "drivers_license", or "unknown"
        """
        # Downscale image for faster classification (512px is sufficient)
        max_dimension = 512
        width, height = image.size
        
        if max(width, height) > max_dimension:
            scale = max_dimension / max(width, height)
            new_size = (int(width * scale), int(height * scale))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
        
        # Convert image to data URL for API transmission
        image_url = DocumentPreprocessor.image_to_data_url(image)
        
        try:
            # Call Fireworks AI vision model
            response = self.client.chat.completions.create(
                model=Config.FIREWORKS_CLASSIFIER_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": self.get_classification_prompt()},
                            {"type": "image_url", "image_url": {"url": image_url}}
                        ]
                    }
                ],
                temperature=0.0,  # Deterministic output
                max_tokens=10,  # Only need single word response
            )
            
            # Extract and normalize response
            result = response.choices[0].message.content.strip().upper()
            
            # Map various response formats to internal types
            type_mapping = {
                "PASSPORT": "passport",
                "DRIVERS_LICENSE": "drivers_license",
                "DRIVER_LICENSE": "drivers_license",
                "DRIVER'S_LICENSE": "drivers_license",
                "DRIVINGLICENSE": "drivers_license",
                "LICENSE": "drivers_license",
                "UNKNOWN": "unknown"
            }
            
            return type_mapping.get(result, "unknown")
            
        except Exception as e:
            print(f"Classification error: {e}")
            return "unknown"

