"""
Main rendering pipeline for RenderHouse Studio.

Orchestrates the complete product rendering workflow:
1. Background removal
2. Blender scene setup
3. Rendering
4. Output management
"""

import json
import logging
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional, Union

from PIL import Image

from renderhouse.config import RenderConfig, OutputFormat
from renderhouse.background import BackgroundRemover

logger = logging.getLogger(__name__)


class RenderError(Exception):
    """Custom exception for rendering errors."""
    pass


class BlenderNotFoundError(RenderError):
    """Raised when Blender executable cannot be found."""
    pass


class ProductRenderer:
    """
    Main product rendering class.

    Handles the complete pipeline from input image to final render,
    including background removal and Blender scene generation.
    """

    def __init__(self, config: Optional[RenderConfig] = None):
        """
        Initialize the renderer.

        Args:
            config: Rendering configuration. Uses defaults if not provided.
        """
        self.config = config or RenderConfig()
        self._bg_remover: Optional[BackgroundRemover] = None
        self._temp_dir: Optional[Path] = None

    @property
    def bg_remover(self) -> BackgroundRemover:
        """Lazy-load the background remover."""
        if self._bg_remover is None:
            self._bg_remover = BackgroundRemover(
                alpha_matting=self.config.background_alpha_matting,
            )
        return self._bg_remover

    def _get_temp_dir(self) -> Path:
        """Get or create temporary directory for intermediate files."""
        if self._temp_dir is None:
            self._temp_dir = Path(tempfile.mkdtemp(prefix="renderhouse_"))
        return self._temp_dir

    def _verify_blender(self) -> str:
        """Verify Blender is available and return its path."""
        blender_path = self.config.blender_path

        try:
            result = subprocess.run(
                [blender_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                version_line = result.stdout.strip().split('\n')[0]
                logger.info(f"Found Blender: {version_line}")
                return blender_path
        except FileNotFoundError:
            pass
        except subprocess.TimeoutExpired:
            pass

        raise BlenderNotFoundError(
            f"Blender not found at '{blender_path}'. "
            "Please install Blender 4.0+ and ensure it's in your PATH, "
            "or set the blender_path in RenderConfig."
        )

    def _generate_output_filename(self) -> str:
        """Generate output filename with timestamp."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        prefix = self.config.output.filename_prefix
        extension = self.config.output.format.value.lower()
        return f"{prefix}_{timestamp}.{extension}"

    def render(
        self,
        input_image: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
        skip_background_removal: bool = False,
    ) -> Path:
        """
        Render a product image.

        Args:
            input_image: Path to the input product image
            output_path: Optional custom output path. Auto-generated if not provided.
            skip_background_removal: Skip background removal step

        Returns:
            Path to the rendered output file
        """
        input_path = Path(input_image)
        if not input_path.exists():
            raise FileNotFoundError(f"Input image not found: {input_path}")

        logger.info(f"Starting render for: {input_path}")

        # Verify Blender is available
        blender_path = self._verify_blender()

        # Ensure output directory exists
        self.config.output.output_dir.mkdir(parents=True, exist_ok=True)

        # Determine output path
        if output_path is None:
            output_filename = self._generate_output_filename()
            output_path = self.config.output.output_dir / output_filename
        else:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

        # Get temp directory for intermediate files
        temp_dir = self._get_temp_dir()

        # Step 1: Background removal
        if self.config.remove_background and not skip_background_removal:
            logger.info("Removing background...")
            processed_image = self.bg_remover.remove_background(input_path)
            processed_path = temp_dir / "processed_input.png"
            processed_image.save(processed_path, "PNG")
            logger.info(f"Background removed, saved to: {processed_path}")
        else:
            processed_path = input_path
            logger.info("Skipping background removal")

        # Step 2: Run Blender rendering
        logger.info("Starting Blender render...")
        self._run_blender_render(
            image_path=str(processed_path),
            output_path=str(output_path),
            blender_path=blender_path,
        )

        logger.info(f"Render complete: {output_path}")
        return output_path

    def _run_blender_render(
        self,
        image_path: str,
        output_path: str,
        blender_path: str,
    ):
        """
        Execute Blender in headless mode to render the scene.

        Args:
            image_path: Path to processed input image
            output_path: Path for rendered output
            blender_path: Path to Blender executable
        """
        # Get path to scene.py
        scene_script = Path(__file__).parent / "scene.py"

        if not scene_script.exists():
            raise RenderError(f"Scene script not found: {scene_script}")

        # Build config JSON
        render_config = {
            "width": self.config.output.width,
            "height": self.config.output.height,
            "samples": self.config.engine.samples,
            "engine": self.config.engine.engine,
            "camera_location": list(self.config.camera.location),
            "camera_rotation": list(self.config.camera.rotation),
            "light_intensity": self.config.lighting.intensity_multiplier,
            "transparent_background": self.config.output.transparent_background,
        }

        config_json = json.dumps(render_config)

        # Build Blender command
        cmd = [
            blender_path,
            "--background",
            "--python", str(scene_script),
            "--",
            image_path,
            output_path,
            config_json,
        ]

        logger.debug(f"Blender command: {' '.join(cmd)}")

        # Execute Blender
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,  # 10 minute timeout
            )

            if result.returncode != 0:
                logger.error(f"Blender stderr: {result.stderr}")
                raise RenderError(
                    f"Blender render failed with code {result.returncode}: "
                    f"{result.stderr[-500:] if result.stderr else 'No error output'}"
                )

            # Log Blender output for debugging
            if result.stdout:
                for line in result.stdout.split('\n')[-20:]:
                    if line.strip():
                        logger.debug(f"Blender: {line}")

        except subprocess.TimeoutExpired:
            raise RenderError("Blender render timed out after 10 minutes")
        except FileNotFoundError:
            raise BlenderNotFoundError(f"Blender not found at: {blender_path}")

    def render_batch(
        self,
        input_images: list[Union[str, Path]],
        output_dir: Optional[Union[str, Path]] = None,
    ) -> list[Path]:
        """
        Render multiple product images.

        Args:
            input_images: List of input image paths
            output_dir: Optional output directory (uses config default if not provided)

        Returns:
            List of output file paths
        """
        if output_dir:
            original_output_dir = self.config.output.output_dir
            self.config.output.output_dir = Path(output_dir)

        output_paths = []
        total = len(input_images)

        for i, input_path in enumerate(input_images, 1):
            logger.info(f"Rendering {i}/{total}: {input_path}")
            try:
                output_path = self.render(input_path)
                output_paths.append(output_path)
            except Exception as e:
                logger.error(f"Failed to render {input_path}: {e}")
                continue

        if output_dir:
            self.config.output.output_dir = original_output_dir

        logger.info(f"Batch render complete: {len(output_paths)}/{total} successful")
        return output_paths

    def preview(
        self,
        input_image: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
    ) -> Path:
        """
        Generate a quick preview render with reduced quality.

        Uses fewer samples and potentially EEVEE for faster results.

        Args:
            input_image: Path to input image
            output_path: Optional output path

        Returns:
            Path to preview image
        """
        # Store original settings
        original_samples = self.config.engine.samples
        original_engine = self.config.engine.engine

        # Use preview settings
        self.config.engine.samples = self.config.engine.preview_samples
        self.config.engine.engine = "BLENDER_EEVEE_NEXT"

        # Modify output filename for preview
        if output_path is None:
            self.config.output.filename_prefix = "preview"

        try:
            result = self.render(input_image, output_path)
        finally:
            # Restore original settings
            self.config.engine.samples = original_samples
            self.config.engine.engine = original_engine
            self.config.output.filename_prefix = "render"

        return result

    def cleanup(self):
        """Clean up temporary files."""
        if self._temp_dir and self._temp_dir.exists():
            import shutil
            shutil.rmtree(self._temp_dir)
            self._temp_dir = None
            logger.debug("Cleaned up temporary files")


def render_product(
    input_image: Union[str, Path],
    output_path: Optional[Union[str, Path]] = None,
    width: int = 1080,
    height: int = 1920,
    remove_background: bool = True,
) -> Path:
    """
    Simple function to render a product image.

    Convenience wrapper for quick usage without manual configuration.

    Args:
        input_image: Path to input product image
        output_path: Optional output path (auto-generated if not provided)
        width: Output width (default: 1080 for Instagram)
        height: Output height (default: 1920 for Instagram story)
        remove_background: Whether to remove the image background

    Returns:
        Path to rendered output file
    """
    config = RenderConfig()
    config.output.width = width
    config.output.height = height
    config.remove_background = remove_background

    renderer = ProductRenderer(config)
    try:
        return renderer.render(input_image, output_path)
    finally:
        renderer.cleanup()
