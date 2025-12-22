"""
Image Loader Utility Module

Provides safe image loading, validation, and conversion utilities.
"""

import os
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image


class ImageLoadError(Exception):
    """Custom exception for image loading errors."""
    pass


class ImageLoader:
    """
    Utility class for safe image loading and validation.
    """

    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp'}
    MAX_IMAGE_SIZE = 50 * 1024 * 1024  # 50 MB

    @staticmethod
    def validate_image_path(image_path: str) -> None:
        """
        Validate that the image path exists and is a supported format.

        Args:
            image_path: Path to the image file

        Raises:
            ImageLoadError: If validation fails
        """
        if not os.path.exists(image_path):
            raise ImageLoadError(f"Image file not found: {image_path}")

        if not os.path.isfile(image_path):
            raise ImageLoadError(f"Path is not a file: {image_path}")

        # Check file extension
        file_ext = Path(image_path).suffix.lower()
        if file_ext not in ImageLoader.SUPPORTED_FORMATS:
            raise ImageLoadError(
                f"Unsupported image format: {file_ext}. "
                f"Supported formats: {', '.join(ImageLoader.SUPPORTED_FORMATS)}"
            )

        # Check file size
        file_size = os.path.getsize(image_path)
        if file_size > ImageLoader.MAX_IMAGE_SIZE:
            raise ImageLoadError(
                f"Image file too large: {file_size / 1024 / 1024:.2f}MB. "
                f"Maximum size: {ImageLoader.MAX_IMAGE_SIZE / 1024 / 1024}MB"
            )

        if file_size == 0:
            raise ImageLoadError("Image file is empty")

    @staticmethod
    def load_image(image_path: str, convert_mode: Optional[str] = None) -> Image.Image:
        """
        Safely load an image file.

        Args:
            image_path: Path to the image file
            convert_mode: Optional PIL mode to convert to (e.g., 'RGB', 'L')

        Returns:
            PIL Image object

        Raises:
            ImageLoadError: If loading fails
        """
        ImageLoader.validate_image_path(image_path)

        try:
            img = Image.open(image_path)

            # Verify it's a valid image by loading the data
            img.verify()

            # Re-open since verify() closes the file
            img = Image.open(image_path)

            if convert_mode:
                img = img.convert(convert_mode)

            return img

        except Exception as e:
            raise ImageLoadError(f"Failed to load image: {str(e)}")

    @staticmethod
    def get_image_info(image_path: str) -> dict:
        """
        Extract metadata information from an image.

        Args:
            image_path: Path to the image file

        Returns:
            Dictionary containing image metadata
        """
        ImageLoader.validate_image_path(image_path)

        try:
            with Image.open(image_path) as img:
                info = {
                    'filename': Path(image_path).name,
                    'format': img.format,
                    'mode': img.mode,
                    'size': img.size,
                    'width': img.width,
                    'height': img.height,
                    'file_size_bytes': os.path.getsize(image_path),
                }

                # Add EXIF data if available
                if hasattr(img, '_getexif') and img._getexif():
                    info['has_exif'] = True
                else:
                    info['has_exif'] = False

                return info

        except Exception as e:
            raise ImageLoadError(f"Failed to extract image info: {str(e)}")

    @staticmethod
    def ensure_output_dir(output_dir: str) -> None:
        """
        Ensure the output directory exists, create if it doesn't.

        Args:
            output_dir: Path to the output directory
        """
        os.makedirs(output_dir, exist_ok=True)
