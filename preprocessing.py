"""Document preprocessing module

Handles image preprocessing including:
- File integrity verification (hashing)
- Image loading and normalization
- Resolution standardization
- Format conversion for API transmission
"""

import base64
from io import BytesIO
from typing import Tuple, Dict
from PIL import Image
import hashlib

from config import Config


class DocumentPreprocessor:
    """Handles document image preprocessing and format conversion
    
    All methods are static as preprocessing doesn't require state.
    """
    
    @staticmethod
    def get_file_hash(file_path: str) -> str:
        """Calculate SHA-256 hash of file for integrity verification
        
        Args:
            file_path: Path to the file to hash
            
        Returns:
            String in format "sha256:hexdigest"
        """
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            # Read in 4KB blocks for memory efficiency
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return f"sha256:{sha256_hash.hexdigest()}"
    
    @staticmethod
    def load_and_preprocess_image(file_path: str) -> Tuple[Image.Image, Dict]:
        """Load and preprocess image for optimal extraction quality
        
        Preprocessing steps:
        1. Load image from file
        2. Convert to RGB if needed
        3. Correct orientation using EXIF data
        4. Standardize resolution (upscale small images, downscale large ones)
        
        Args:
            file_path: Path to image file
            
        Returns:
            Tuple of (processed_image, metadata_dict)
        """
        preprocessing_steps = []
        
        # Load image
        image = Image.open(file_path)
        original_size = image.size
        original_format = image.format
        
        # Convert to RGB if needed (handles RGBA, grayscale, etc.)
        if image.mode != 'RGB':
            image = image.convert('RGB')
            preprocessing_steps.append("convert_to_rgb")
        
        # Get current dimensions
        width, height = image.size
        
        # Apply EXIF orientation correction (fixes rotated mobile photos)
        try:
            from PIL import ImageOps
            image = ImageOps.exif_transpose(image)
            preprocessing_steps.append("exif_orientation_correction")
        except Exception:
            pass  # Skip if EXIF data not available
        
        # Standardize resolution for consistent quality
        max_dimension = max(width, height)
        
        if max_dimension < Config.STANDARD_WIDTH:
            # Upscale small images for better text recognition
            scale_factor = Config.STANDARD_WIDTH / max_dimension
            new_size = (int(width * scale_factor), int(height * scale_factor))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
            preprocessing_steps.append("upscale_resolution")
        elif max_dimension > Config.MAX_WIDTH:
            # Downscale large images to reduce API costs and processing time
            scale_factor = Config.MAX_WIDTH / max_dimension
            new_size = (int(width * scale_factor), int(height * scale_factor))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
            preprocessing_steps.append("downscale_resolution")
        
        # Compile metadata for audit logging
        metadata = {
            "original_size": original_size,
            "processed_size": image.size,
            "original_format": original_format,
            "preprocessing_steps": preprocessing_steps
        }
        
        return image, metadata
    
    @staticmethod
    def image_to_base64(image: Image.Image) -> str:
        """Convert PIL Image to base64 encoded string
        
        Args:
            image: PIL Image object
            
        Returns:
            Base64 encoded string of the image
        """
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        img_bytes = buffered.getvalue()
        return base64.b64encode(img_bytes).decode('utf-8')
    
    @staticmethod
    def image_to_data_url(image: Image.Image) -> str:
        """Convert PIL Image to data URL for embedding in API requests
        
        Args:
            image: PIL Image object
            
        Returns:
            Data URL string (data:image/png;base64,...)
        """
        base64_str = DocumentPreprocessor.image_to_base64(image)
        return f"data:image/png;base64,{base64_str}"

