"""Tests for configuration module."""

import pytest
from pathlib import Path

from renderhouse.config import (
    RenderConfig,
    CameraConfig,
    LightingConfig,
    OutputConfig,
    RenderEngineConfig,
    OutputFormat,
    LightingPreset,
)


class TestRenderConfig:
    """Tests for RenderConfig class."""

    def test_default_config(self):
        """Test that default config is created properly."""
        config = RenderConfig()

        assert config.output.width == 1080
        assert config.output.height == 1920
        assert config.remove_background is True
        assert config.engine.engine == "CYCLES"

    def test_instagram_story_preset(self):
        """Test Instagram story preset."""
        config = RenderConfig.for_instagram_story()

        assert config.output.width == 1080
        assert config.output.height == 1920

    def test_instagram_post_preset(self):
        """Test Instagram post preset."""
        config = RenderConfig.for_instagram_post()

        assert config.output.width == 1080
        assert config.output.height == 1080

    def test_web_preset(self):
        """Test web preset."""
        config = RenderConfig.for_web(1200, 800)

        assert config.output.width == 1200
        assert config.output.height == 800
        assert config.output.format == OutputFormat.WEBP


class TestCameraConfig:
    """Tests for CameraConfig class."""

    def test_default_camera_position(self):
        """Test default camera position."""
        camera = CameraConfig()

        assert camera.location == (0.0, -3.0, 1.5)
        assert camera.focal_length == 50.0

    def test_custom_camera_position(self):
        """Test custom camera position."""
        camera = CameraConfig(
            location=(1.0, -5.0, 2.0),
            focal_length=85.0,
        )

        assert camera.location == (1.0, -5.0, 2.0)
        assert camera.focal_length == 85.0


class TestLightingConfig:
    """Tests for LightingConfig class."""

    def test_three_point_lights(self):
        """Test three-point lighting setup generation."""
        lighting = LightingConfig()
        lights = lighting.get_three_point_lights()

        assert len(lights) == 3

        light_names = [light.name for light in lights]
        assert "Key_Light" in light_names
        assert "Fill_Light" in light_names
        assert "Back_Light" in light_names

    def test_intensity_multiplier(self):
        """Test intensity multiplier affects light energy."""
        lighting = LightingConfig(intensity_multiplier=2.0)
        lights = lighting.get_three_point_lights()

        key_light = next(l for l in lights if l.name == "Key_Light")
        # Default key light is 200, with 2x multiplier should be 400
        assert key_light.energy == 400.0


class TestOutputConfig:
    """Tests for OutputConfig class."""

    def test_default_output_format(self):
        """Test default output format is PNG."""
        output = OutputConfig()

        assert output.format == OutputFormat.PNG
        assert output.transparent_background is True

    def test_output_directory_creation(self):
        """Test output directory path handling."""
        output = OutputConfig(output_dir=Path("/tmp/test_output"))

        assert output.output_dir == Path("/tmp/test_output")
