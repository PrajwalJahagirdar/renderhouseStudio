"""
Background removal module using rembg.

Provides high-quality background removal for product images
with support for alpha matting and edge refinement.
"""

import logging
from pathlib import Path
from typing import Optional, Union
from io import BytesIO

from PIL import Image
import numpy as np

logger = logging.getLogger(__name__)


class BackgroundRemover:
    """
    High-quality background removal for product images.

    Uses rembg under the hood with configurable models and settings
    optimized for product photography.
    """

    # Supported rembg models
    MODELS = {
        "u2net": "General purpose, good quality",
        "u2netp": "Lightweight, faster but lower quality",
        "u2net_human_seg": "Optimized for human subjects",
        "u2net_cloth_seg": "Optimized for clothing",
        "silueta": "Fast, good for simple backgrounds",
        "isnet-general-use": "High quality, general purpose",
        "isnet-anime": "Optimized for anime/illustrations",
    }

    def __init__(
        self,
        model_name: str = "u2net",
        alpha_matting: bool = True,
        alpha_matting_foreground_threshold: int = 240,
        alpha_matting_background_threshold: int = 10,
        alpha_matting_erode_size: int = 10,
    ):
        """
        Initialize the background remover.

        Args:
            model_name: The rembg model to use
            alpha_matting: Enable alpha matting for smoother edges
            alpha_matting_foreground_threshold: Foreground threshold (0-255)
            alpha_matting_background_threshold: Background threshold (0-255)
            alpha_matting_erode_size: Erosion size for edge refinement
        """
        self.model_name = model_name
        self.alpha_matting = alpha_matting
        self.alpha_matting_foreground_threshold = alpha_matting_foreground_threshold
        self.alpha_matting_background_threshold = alpha_matting_background_threshold
        self.alpha_matting_erode_size = alpha_matting_erode_size

        self._session = None

    def _get_session(self):
        """Lazy load the rembg session."""
        if self._session is None:
            try:
                from rembg import new_session
                logger.info(f"Loading rembg model: {self.model_name}")
                self._session = new_session(self.model_name)
            except ImportError:
                raise ImportError(
                    "rembg is required for background removal. "
                    "Install it with: pip install rembg[gpu] or pip install rembg"
                )
        return self._session

    def remove_background(
        self,
        input_image: Union[str, Path, Image.Image, bytes],
        output_path: Optional[Union[str, Path]] = None,
    ) -> Image.Image:
        """
        Remove the background from an image.

        Args:
            input_image: Input image (path, PIL Image, or bytes)
            output_path: Optional path to save the result

        Returns:
            PIL Image with transparent background (RGBA)
        """
        try:
            from rembg import remove
        except ImportError:
            raise ImportError(
                "rembg is required for background removal. "
                "Install it with: pip install rembg[gpu] or pip install rembg"
            )

        # Load image if path provided
        if isinstance(input_image, (str, Path)):
            input_path = Path(input_image)
            if not input_path.exists():
                raise FileNotFoundError(f"Input image not found: {input_path}")
            logger.info(f"Loading image from: {input_path}")
            img = Image.open(input_path)
        elif isinstance(input_image, bytes):
            img = Image.open(BytesIO(input_image))
        else:
            img = input_image

        # Convert to RGB if necessary (some models require it)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")

        logger.info(f"Processing image: {img.size[0]}x{img.size[1]}")

        # Remove background
        session = self._get_session()
        result = remove(
            img,
            session=session,
            alpha_matting=self.alpha_matting,
            alpha_matting_foreground_threshold=self.alpha_matting_foreground_threshold,
            alpha_matting_background_threshold=self.alpha_matting_background_threshold,
            alpha_matting_erode_size=self.alpha_matting_erode_size,
        )

        # Ensure RGBA output
        if result.mode != "RGBA":
            result = result.convert("RGBA")

        logger.info("Background removal complete")

        # Save if output path provided
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            result.save(output_path, "PNG")
            logger.info(f"Saved result to: {output_path}")

        return result

    def get_alpha_mask(
        self,
        input_image: Union[str, Path, Image.Image, bytes],
    ) -> Image.Image:
        """
        Get just the alpha mask from the background removal.

        Args:
            input_image: Input image (path, PIL Image, or bytes)

        Returns:
            Grayscale PIL Image representing the alpha mask
        """
        result = self.remove_background(input_image)
        return result.split()[3]  # Get alpha channel

    def process_batch(
        self,
        input_images: list[Union[str, Path]],
        output_dir: Union[str, Path],
        preserve_names: bool = True,
    ) -> list[Path]:
        """
        Process multiple images in batch.

        Args:
            input_images: List of input image paths
            output_dir: Directory to save processed images
            preserve_names: Keep original filenames (with _nobg suffix)

        Returns:
            List of output file paths
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        output_paths = []
        total = len(input_images)

        for i, input_path in enumerate(input_images, 1):
            input_path = Path(input_path)
            logger.info(f"Processing {i}/{total}: {input_path.name}")

            if preserve_names:
                output_name = f"{input_path.stem}_nobg.png"
            else:
                output_name = f"processed_{i:04d}.png"

            output_path = output_dir / output_name
            self.remove_background(input_path, output_path)
            output_paths.append(output_path)

        logger.info(f"Batch processing complete: {total} images")
        return output_paths


def remove_background_simple(
    input_path: Union[str, Path],
    output_path: Optional[Union[str, Path]] = None,
) -> Image.Image:
    """
    Simple function to remove background with default settings.

    This is a convenience wrapper for quick usage.

    Args:
        input_path: Path to input image
        output_path: Optional path to save result

    Returns:
        PIL Image with transparent background
    """
    remover = BackgroundRemover()
    return remover.remove_background(input_path, output_path)
