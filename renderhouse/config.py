"""
Configuration management for RenderHouse Studio.

Provides dataclasses for type-safe configuration of rendering parameters,
lighting setups, camera positions, and output settings.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional
import os


class OutputFormat(Enum):
    """Supported output image formats."""
    PNG = "PNG"
    JPEG = "JPEG"
    WEBP = "WEBP"


class LightingPreset(Enum):
    """Pre-configured lighting setups."""
    THREE_POINT = "three_point"
    STUDIO = "studio"
    DRAMATIC = "dramatic"
    SOFT = "soft"


@dataclass
class CameraConfig:
    """Camera positioning and settings."""

    # Position (x, y, z) - hero angle by default
    location: tuple[float, float, float] = (0.0, -3.0, 1.5)

    # Rotation in radians (x, y, z)
    rotation: tuple[float, float, float] = (1.2, 0.0, 0.0)

    # Focal length in mm
    focal_length: float = 50.0

    # Depth of field settings
    dof_enabled: bool = False
    dof_focus_distance: float = 3.0
    dof_aperture: float = 2.8


@dataclass
class LightConfig:
    """Individual light configuration."""

    name: str
    light_type: str = "AREA"  # POINT, SUN, SPOT, AREA
    location: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0)
    energy: float = 100.0
    color: tuple[float, float, float] = (1.0, 1.0, 1.0)
    size: float = 2.0  # For area lights


@dataclass
class LightingConfig:
    """Complete lighting setup configuration."""

    preset: LightingPreset = LightingPreset.THREE_POINT

    # Custom lights (used when preset is overridden)
    lights: list[LightConfig] = field(default_factory=list)

    # Global lighting adjustments
    intensity_multiplier: float = 1.0

    # Environment/world settings
    use_environment: bool = True
    environment_color: tuple[float, float, float] = (0.05, 0.05, 0.05)

    def get_three_point_lights(self) -> list[LightConfig]:
        """Generate standard three-point lighting setup."""
        return [
            LightConfig(
                name="Key_Light",
                light_type="AREA",
                location=(2.0, -2.0, 3.0),
                rotation=(0.9, 0.0, 0.8),
                energy=200.0 * self.intensity_multiplier,
                color=(1.0, 0.98, 0.95),
                size=3.0
            ),
            LightConfig(
                name="Fill_Light",
                light_type="AREA",
                location=(-2.5, -1.5, 2.0),
                rotation=(1.0, 0.0, -0.6),
                energy=80.0 * self.intensity_multiplier,
                color=(0.95, 0.97, 1.0),
                size=4.0
            ),
            LightConfig(
                name="Back_Light",
                light_type="AREA",
                location=(0.0, 2.5, 2.5),
                rotation=(-0.8, 0.0, 0.0),
                energy=120.0 * self.intensity_multiplier,
                color=(1.0, 1.0, 1.0),
                size=2.5
            ),
        ]


@dataclass
class OutputConfig:
    """Output and rendering settings."""

    # Resolution (Instagram story: 1080x1920)
    width: int = 1080
    height: int = 1920

    # Output format
    format: OutputFormat = OutputFormat.PNG

    # Quality settings (for JPEG/WEBP)
    quality: int = 95

    # PNG specific
    png_compression: int = 15  # 0-100, higher = more compression

    # Color management
    color_depth: int = 8  # 8 or 16 bit

    # Transparency
    transparent_background: bool = True

    # Output directory
    output_dir: Path = field(default_factory=lambda: Path("output"))

    # Filename prefix
    filename_prefix: str = "render"

    def __post_init__(self):
        """Ensure output directory exists."""
        self.output_dir = Path(self.output_dir)


@dataclass
class RenderEngineConfig:
    """Blender render engine settings."""

    # Engine: CYCLES or BLENDER_EEVEE_NEXT
    engine: str = "CYCLES"

    # Device: CPU, GPU, or AUTO
    device: str = "AUTO"

    # Cycles specific
    samples: int = 128
    use_denoising: bool = True
    denoiser: str = "OPENIMAGEDENOISE"  # or OPTIX for NVIDIA

    # Performance
    tile_size: int = 256
    use_adaptive_sampling: bool = True
    adaptive_threshold: float = 0.01

    # Preview settings (for faster iteration)
    preview_samples: int = 32


@dataclass
class RenderConfig:
    """
    Main configuration class for the rendering pipeline.

    Aggregates all sub-configurations into a single, type-safe config object.
    """

    # Sub-configurations
    camera: CameraConfig = field(default_factory=CameraConfig)
    lighting: LightingConfig = field(default_factory=LightingConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    engine: RenderEngineConfig = field(default_factory=RenderEngineConfig)

    # Background removal settings
    remove_background: bool = True
    background_alpha_matting: bool = True

    # Product plane settings
    plane_scale: float = 1.0
    plane_position: tuple[float, float, float] = (0.0, 0.0, 0.0)

    # Blender executable path (auto-detect if None)
    blender_path: Optional[str] = None

    def __post_init__(self):
        """Initialize and validate configuration."""
        if self.blender_path is None:
            self.blender_path = self._find_blender()

    def _find_blender(self) -> str:
        """Auto-detect Blender installation."""
        # Common installation paths
        paths = [
            "/usr/bin/blender",
            "/usr/local/bin/blender",
            "/snap/bin/blender",
            "/Applications/Blender.app/Contents/MacOS/Blender",
            os.path.expanduser("~/blender/blender"),
        ]

        # Check PATH first
        import shutil
        blender_in_path = shutil.which("blender")
        if blender_in_path:
            return blender_in_path

        # Check common paths
        for path in paths:
            if os.path.isfile(path) and os.access(path, os.X_OK):
                return path

        # Default to assuming it's in PATH
        return "blender"

    @classmethod
    def for_instagram_story(cls) -> "RenderConfig":
        """Factory method for Instagram story dimensions (1080x1920)."""
        config = cls()
        config.output.width = 1080
        config.output.height = 1920
        return config

    @classmethod
    def for_instagram_post(cls) -> "RenderConfig":
        """Factory method for Instagram post dimensions (1080x1080)."""
        config = cls()
        config.output.width = 1080
        config.output.height = 1080
        return config

    @classmethod
    def for_web(cls, width: int = 1200, height: int = 1200) -> "RenderConfig":
        """Factory method for web/e-commerce dimensions."""
        config = cls()
        config.output.width = width
        config.output.height = height
        config.output.format = OutputFormat.WEBP
        return config
