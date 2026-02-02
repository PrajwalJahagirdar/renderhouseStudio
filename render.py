#!/usr/bin/env python3
"""
RenderHouse Studio - Product Rendering Script

Entry point script for rendering product images with professional lighting.

Usage:
    python render.py <input_image> [options]

Examples:
    # Basic render (Instagram story dimensions)
    python render.py product.jpg

    # Custom output path
    python render.py product.jpg -o rendered_product.png

    # Instagram post dimensions
    python render.py product.jpg --instagram-post

    # High quality with more samples
    python render.py product.jpg --samples 256

    # Quick preview
    python render.py product.jpg --preview

    # Skip background removal (if already transparent)
    python render.py product.png --no-rembg
"""

import sys
from pathlib import Path

# Add project root to path for development
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from renderhouse.cli import main

if __name__ == "__main__":
    # If no command specified, default to "render"
    if len(sys.argv) > 1 and sys.argv[1] not in ["render", "batch", "preview", "rembg", "-h", "--help", "-v", "--version"]:
        # Insert "render" command
        sys.argv.insert(1, "render")

    sys.exit(main())
