"""
REST API for RenderHouse Studio.

Provides HTTP endpoints for the rendering pipeline using FastAPI.
"""

import asyncio
import logging
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from renderhouse.config import RenderConfig, OutputFormat
from renderhouse.renderer import ProductRenderer, RenderError, BlenderNotFoundError
from renderhouse.background import BackgroundRemover

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="RenderHouse Studio API",
    description="Professional product rendering pipeline API",
    version="0.1.0",
)

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories for uploads and renders
UPLOAD_DIR = Path("uploads")
RENDER_DIR = Path("output")
UPLOAD_DIR.mkdir(exist_ok=True)
RENDER_DIR.mkdir(exist_ok=True)

# In-memory job tracking (in production, use Redis or database)
render_jobs = {}


class RenderOptions(BaseModel):
    """Render configuration options."""
    width: int = 1080
    height: int = 1920
    format: str = "PNG"
    remove_background: bool = True
    alpha_matting: bool = True
    engine: str = "CYCLES"
    samples: int = 128
    device: str = "AUTO"
    light_intensity: float = 1.0
    preset: Optional[str] = None  # instagram_story, instagram_post, web


class RenderJob(BaseModel):
    """Render job status."""
    job_id: str
    status: str  # pending, processing, completed, failed
    progress: int = 0
    input_filename: str
    output_filename: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    blender_available: bool
    version: str


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Check API and Blender availability."""
    config = RenderConfig()
    renderer = ProductRenderer(config)

    blender_available = True
    try:
        renderer._verify_blender()
    except BlenderNotFoundError:
        blender_available = False

    return HealthResponse(
        status="healthy",
        blender_available=blender_available,
        version="0.1.0"
    )


@app.get("/api/presets")
async def get_presets():
    """Get available render presets."""
    return {
        "presets": [
            {
                "id": "instagram_story",
                "name": "Instagram Story",
                "width": 1080,
                "height": 1920,
                "description": "Vertical format for Instagram stories"
            },
            {
                "id": "instagram_post",
                "name": "Instagram Post",
                "width": 1080,
                "height": 1080,
                "description": "Square format for Instagram feed"
            },
            {
                "id": "web",
                "name": "Web/E-commerce",
                "width": 1200,
                "height": 1200,
                "description": "Square format optimized for web"
            },
            {
                "id": "custom",
                "name": "Custom",
                "width": None,
                "height": None,
                "description": "Custom dimensions"
            }
        ],
        "formats": ["PNG", "JPEG", "WEBP"],
        "engines": [
            {"id": "CYCLES", "name": "Cycles", "description": "High quality ray tracing"},
            {"id": "BLENDER_EEVEE_NEXT", "name": "EEVEE", "description": "Fast real-time rendering"}
        ],
        "devices": [
            {"id": "AUTO", "name": "Auto", "description": "Automatically select best device"},
            {"id": "CPU", "name": "CPU", "description": "Use CPU for rendering"},
            {"id": "GPU", "name": "GPU", "description": "Use GPU for rendering"}
        ]
    }


@app.post("/api/upload")
async def upload_image(file: UploadFile = File(...)):
    """Upload a product image for rendering."""
    # Validate file type
    allowed_types = {"image/jpeg", "image/png", "image/webp", "image/gif"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file.content_type}. Allowed: {allowed_types}"
        )

    # Generate unique filename
    ext = Path(file.filename).suffix or ".png"
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = UPLOAD_DIR / unique_filename

    # Save uploaded file
    try:
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    return {
        "filename": unique_filename,
        "original_name": file.filename,
        "size": len(content),
        "path": str(file_path)
    }


@app.post("/api/render", response_model=RenderJob)
async def start_render(
    background_tasks: BackgroundTasks,
    filename: str = Form(...),
    width: int = Form(1080),
    height: int = Form(1920),
    format: str = Form("PNG"),
    remove_background: bool = Form(True),
    alpha_matting: bool = Form(True),
    engine: str = Form("CYCLES"),
    samples: int = Form(128),
    device: str = Form("AUTO"),
    light_intensity: float = Form(1.0),
    preset: Optional[str] = Form(None),
):
    """Start a render job."""
    input_path = UPLOAD_DIR / filename
    if not input_path.exists():
        raise HTTPException(status_code=404, detail="Uploaded file not found")

    # Apply preset if specified
    if preset == "instagram_story":
        width, height = 1080, 1920
    elif preset == "instagram_post":
        width, height = 1080, 1080
    elif preset == "web":
        width, height = 1200, 1200

    # Create job
    job_id = str(uuid.uuid4())
    job = RenderJob(
        job_id=job_id,
        status="pending",
        progress=0,
        input_filename=filename,
        created_at=datetime.now().isoformat()
    )
    render_jobs[job_id] = job.model_dump()

    # Build render config
    options = RenderOptions(
        width=width,
        height=height,
        format=format,
        remove_background=remove_background,
        alpha_matting=alpha_matting,
        engine=engine,
        samples=samples,
        device=device,
        light_intensity=light_intensity
    )

    # Start background render task
    background_tasks.add_task(process_render, job_id, str(input_path), options)

    return job


def process_render(job_id: str, input_path: str, options: RenderOptions):
    """Process render in background."""
    try:
        render_jobs[job_id]["status"] = "processing"
        render_jobs[job_id]["progress"] = 10

        # Build config
        config = RenderConfig()
        config.output.width = options.width
        config.output.height = options.height
        config.output.format = OutputFormat[options.format]
        config.remove_background = options.remove_background
        config.background_alpha_matting = options.alpha_matting
        config.engine.engine = options.engine
        config.engine.samples = options.samples
        config.engine.device = options.device
        config.lighting.intensity_multiplier = options.light_intensity
        config.output.output_dir = RENDER_DIR

        render_jobs[job_id]["progress"] = 20

        # Create renderer and render
        renderer = ProductRenderer(config)

        render_jobs[job_id]["progress"] = 30

        output_path = renderer.render(input_path)

        render_jobs[job_id]["progress"] = 100
        render_jobs[job_id]["status"] = "completed"
        render_jobs[job_id]["output_filename"] = output_path.name
        render_jobs[job_id]["completed_at"] = datetime.now().isoformat()

        renderer.cleanup()

    except BlenderNotFoundError as e:
        render_jobs[job_id]["status"] = "failed"
        render_jobs[job_id]["error"] = "Blender not found. Please install Blender 4.0+"
        logger.error(f"Render {job_id} failed: {e}")
    except RenderError as e:
        render_jobs[job_id]["status"] = "failed"
        render_jobs[job_id]["error"] = str(e)
        logger.error(f"Render {job_id} failed: {e}")
    except Exception as e:
        render_jobs[job_id]["status"] = "failed"
        render_jobs[job_id]["error"] = f"Unexpected error: {str(e)}"
        logger.error(f"Render {job_id} failed: {e}")


@app.get("/api/render/{job_id}", response_model=RenderJob)
async def get_render_status(job_id: str):
    """Get render job status."""
    if job_id not in render_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return render_jobs[job_id]


@app.get("/api/render/{job_id}/download")
async def download_render(job_id: str):
    """Download rendered image."""
    if job_id not in render_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = render_jobs[job_id]
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Render not completed")

    output_path = RENDER_DIR / job["output_filename"]
    if not output_path.exists():
        raise HTTPException(status_code=404, detail="Output file not found")

    return FileResponse(
        output_path,
        media_type="image/png",
        filename=job["output_filename"]
    )


@app.get("/api/uploads/{filename}")
async def get_uploaded_image(filename: str):
    """Get uploaded image for preview."""
    file_path = UPLOAD_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(file_path)


@app.get("/api/renders/{filename}")
async def get_rendered_image(filename: str):
    """Get rendered image."""
    file_path = RENDER_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(file_path)


@app.post("/api/rembg")
async def remove_background_only(file: UploadFile = File(...)):
    """Remove background from an image without full render."""
    # Validate file type
    allowed_types = {"image/jpeg", "image/png", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type: {file.content_type}"
        )

    # Save uploaded file
    ext = Path(file.filename).suffix or ".png"
    input_filename = f"{uuid.uuid4()}{ext}"
    input_path = UPLOAD_DIR / input_filename

    try:
        with open(input_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        # Remove background
        remover = BackgroundRemover(alpha_matting=True)
        result = remover.remove_background(input_path)

        # Save result
        output_filename = f"{uuid.uuid4()}.png"
        output_path = RENDER_DIR / output_filename
        result.save(output_path, "PNG")

        return {
            "success": True,
            "output_filename": output_filename,
            "download_url": f"/api/renders/{output_filename}"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup input file
        if input_path.exists():
            input_path.unlink()


@app.delete("/api/jobs/{job_id}")
async def delete_job(job_id: str):
    """Delete a render job and its files."""
    if job_id not in render_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = render_jobs[job_id]

    # Delete output file if exists
    if job.get("output_filename"):
        output_path = RENDER_DIR / job["output_filename"]
        if output_path.exists():
            output_path.unlink()

    # Delete from jobs
    del render_jobs[job_id]

    return {"success": True}


@app.get("/api/jobs")
async def list_jobs():
    """List all render jobs."""
    return {"jobs": list(render_jobs.values())}


def run_api(host: str = "0.0.0.0", port: int = 8000):
    """Run the API server."""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_api()
