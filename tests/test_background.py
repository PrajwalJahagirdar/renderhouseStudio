"""Tests for background removal module."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
import numpy as np

from renderhouse.background import BackgroundRemover, remove_background_simple


class TestBackgroundRemover:
    """Tests for BackgroundRemover class."""

    def test_initialization(self):
        """Test BackgroundRemover initialization."""
        remover = BackgroundRemover(
            model_name="u2net",
            alpha_matting=True,
        )

        assert remover.model_name == "u2net"
        assert remover.alpha_matting is True
        assert remover._session is None  # Lazy loaded

    def test_supported_models(self):
        """Test that MODELS dictionary contains expected models."""
        assert "u2net" in BackgroundRemover.MODELS
        assert "u2netp" in BackgroundRemover.MODELS
        assert "isnet-general-use" in BackgroundRemover.MODELS

    @patch("renderhouse.background.BackgroundRemover._get_session")
    @patch("renderhouse.background.remove")
    def test_remove_background_from_path(self, mock_remove, mock_session):
        """Test background removal from file path."""
        # Create a test image
        test_image = Image.new("RGBA", (100, 100), (255, 0, 0, 255))
        mock_remove.return_value = test_image

        with patch.object(Image, "open", return_value=test_image):
            with patch.object(Path, "exists", return_value=True):
                remover = BackgroundRemover()
                result = remover.remove_background("/fake/path/image.jpg")

        assert result.mode == "RGBA"
        mock_remove.assert_called_once()

    @patch("renderhouse.background.BackgroundRemover._get_session")
    @patch("renderhouse.background.remove")
    def test_remove_background_from_pil_image(self, mock_remove, mock_session):
        """Test background removal from PIL Image."""
        input_image = Image.new("RGB", (100, 100), (255, 0, 0))
        output_image = Image.new("RGBA", (100, 100), (255, 0, 0, 255))
        mock_remove.return_value = output_image

        remover = BackgroundRemover()
        result = remover.remove_background(input_image)

        assert result.mode == "RGBA"

    def test_file_not_found(self):
        """Test that FileNotFoundError is raised for missing files."""
        remover = BackgroundRemover()

        with pytest.raises(FileNotFoundError):
            remover.remove_background("/nonexistent/path/image.jpg")


class TestHelperFunctions:
    """Tests for module helper functions."""

    @patch("renderhouse.background.BackgroundRemover.remove_background")
    def test_remove_background_simple(self, mock_remove):
        """Test simple removal function."""
        mock_remove.return_value = Image.new("RGBA", (100, 100))

        result = remove_background_simple("/fake/path.jpg")

        mock_remove.assert_called_once()
