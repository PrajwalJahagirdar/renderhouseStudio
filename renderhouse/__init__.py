"""
RenderHouse Studio - Product Rendering Pipeline

A production-ready Python library for creating professional product renders
using Blender's headless mode with automatic background removal.
"""

__version__ = "0.1.0"
__author__ = "RenderHouse Studio"

from renderhouse.config import RenderConfig
from renderhouse.renderer import ProductRenderer

__all__ = ["RenderConfig", "ProductRenderer", "__version__"]
