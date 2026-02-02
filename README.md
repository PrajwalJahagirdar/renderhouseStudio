# RenderHouse Studio

Professional product rendering pipeline using Blender's Python API with automatic background removal.

## Features

- **Automatic Background Removal**: Uses rembg for high-quality background removal with alpha matting
- **Professional Lighting**: Three-point lighting setup optimized for product photography
- **Hero Camera Angle**: Pre-configured camera positioning for appealing product shots
- **Instagram Ready**: Default output dimensions for Instagram stories (1080x1920)
- **Batch Processing**: Render multiple products in one command
- **GPU Acceleration**: Supports CUDA, OptiX, Metal, and HIP for fast renders

## Requirements

- Python 3.11+
- Blender 4.0+ (must be installed separately)
- ~2GB disk space for rembg models (downloaded on first use)

## Installation

```bash
# Clone the repository
git clone https://github.com/renderhouse/studio.git
cd studio

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Or install as package
pip install -e .
```

### Installing Blender

**Linux (Ubuntu/Debian)**:
```bash
sudo snap install blender --classic
```

**macOS**:
```bash
brew install --cask blender
```

**Windows**:
Download from [blender.org](https://www.blender.org/download/)

## Quick Start

```bash
# Basic render (Instagram story dimensions)
python render.py product.jpg

# Custom output path
python render.py product.jpg -o my_render.png

# Instagram post (square)
python render.py product.jpg --instagram-post

# High quality with more samples
python render.py product.jpg --samples 256

# Quick preview (faster, lower quality)
python render.py preview product.jpg

# Skip background removal (if image already has transparent background)
python render.py product.png --no-rembg
```

## CLI Commands

### `render` - Render a single product image

```bash
python render.py render <input> [options]

Options:
  -o, --output           Output file path
  --output-dir           Output directory (default: output)
  --width                Output width (default: 1080)
  --height               Output height (default: 1920)
  --instagram-story      Use Instagram story dimensions (1080x1920)
  --instagram-post       Use Instagram post dimensions (1080x1080)
  --samples              Render samples (default: 128)
  --engine               Render engine: cycles or eevee
  --device               Compute device: auto, cpu, gpu
  --format               Output format: png, jpeg, webp
  --no-rembg             Skip background removal
  --light-intensity      Light intensity multiplier (default: 1.0)
  --blender-path         Custom Blender executable path
```

### `batch` - Render multiple images

```bash
python render.py batch image1.jpg image2.jpg *.png -o output_folder/
```

### `preview` - Quick preview render

```bash
python render.py preview product.jpg
```

### `rembg` - Background removal only

```bash
python render.py rembg product.jpg -o product_nobg.png
```

## Python API

```python
from renderhouse import RenderConfig, ProductRenderer

# Basic usage
from renderhouse.renderer import render_product

output_path = render_product("product.jpg")
print(f"Rendered to: {output_path}")

# Advanced configuration
config = RenderConfig()
config.output.width = 1080
config.output.height = 1080
config.engine.samples = 256
config.lighting.intensity_multiplier = 1.2

renderer = ProductRenderer(config)
result = renderer.render("product.jpg", "output/my_render.png")

# Batch processing
renderer.render_batch(
    ["product1.jpg", "product2.jpg", "product3.jpg"],
    output_dir="renders/"
)

# Quick preview
renderer.preview("product.jpg")
```

## Configuration Presets

```python
from renderhouse import RenderConfig

# Instagram story (1080x1920)
config = RenderConfig.for_instagram_story()

# Instagram post (1080x1080)
config = RenderConfig.for_instagram_post()

# Web/e-commerce
config = RenderConfig.for_web(width=1200, height=1200)
```

## Web Interface

RenderHouse Studio includes a web-based interface built with React.

### Running the Web App

**1. Start the API server:**
```bash
# From the project root
python -m renderhouse.api
# Or with uvicorn for development
uvicorn renderhouse.api:app --reload --port 8000
```

**2. Start the React frontend:**
```bash
cd frontend
npm install
npm run dev
```

**3. Open your browser:**
Navigate to `http://localhost:5173`

### Web API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check and Blender status |
| `/api/presets` | GET | Get available render presets |
| `/api/upload` | POST | Upload product image |
| `/api/render` | POST | Start a render job |
| `/api/render/{job_id}` | GET | Get render job status |
| `/api/render/{job_id}/download` | GET | Download rendered image |
| `/api/rembg` | POST | Remove background only |
| `/api/jobs` | GET | List all render jobs |

### Web Interface Features

- Drag-and-drop image upload
- Real-time render progress tracking
- Configurable render settings (resolution, quality, format)
- Preset support (Instagram Story, Instagram Post, Web)
- Render history with download links
- Background removal preview

## Project Structure

```
renderhouse-studio/
├── renderhouse/
│   ├── __init__.py      # Package exports
│   ├── config.py        # Configuration dataclasses
│   ├── background.py    # Background removal (rembg)
│   ├── scene.py         # Blender scene setup
│   ├── renderer.py      # Main rendering pipeline
│   ├── cli.py           # Command-line interface
│   └── api.py           # FastAPI REST API
├── frontend/            # React frontend
│   ├── src/
│   │   ├── components/  # React components
│   │   ├── services/    # API service layer
│   │   └── styles/      # CSS styles
│   ├── package.json
│   └── vite.config.js
├── tests/
│   ├── test_config.py
│   └── test_background.py
├── output/              # Default output directory
├── render.py            # Entry point script
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Lighting Setup

The default three-point lighting setup includes:

1. **Key Light** (Front-right): Main light source, slightly warm color temperature
2. **Fill Light** (Front-left): Softer, fills shadows, slightly cool
3. **Back Light** (Behind): Creates rim lighting for subject separation

Adjust intensity with `--light-intensity`:
```bash
python render.py product.jpg --light-intensity 1.5  # Brighter
python render.py product.jpg --light-intensity 0.8  # Dimmer
```

## Performance Tips

1. **Use GPU rendering** for 5-10x speedup:
   ```bash
   python render.py product.jpg --device gpu
   ```

2. **Reduce samples for previews**:
   ```bash
   python render.py product.jpg --samples 32
   ```

3. **Use EEVEE for faster (but less realistic) renders**:
   ```bash
   python render.py product.jpg --engine eevee
   ```

4. **Skip background removal** if your image already has transparency:
   ```bash
   python render.py product.png --no-rembg
   ```

## Troubleshooting

### "Blender not found"

Ensure Blender is installed and in your PATH, or specify the path:
```bash
python render.py product.jpg --blender-path /path/to/blender
```

### Slow background removal

The first run downloads the rembg model (~170MB). Subsequent runs are faster.

For GPU acceleration, install ONNX Runtime GPU:
```bash
pip install onnxruntime-gpu
```

### Out of memory

- Reduce render samples: `--samples 64`
- Use CPU rendering: `--device cpu`
- Close other GPU-intensive applications

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions welcome! Please read our contributing guidelines and submit pull requests.
