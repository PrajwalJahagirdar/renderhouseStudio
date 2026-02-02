"""
Blender scene setup module.

This module is designed to be executed within Blender's Python environment.
It handles scene creation, lighting setup, camera positioning, and material creation.

NOTE: This module requires the 'bpy' module which is only available when
running inside Blender. The main renderer module handles launching Blender
with this script.
"""

import math
from typing import Optional, Any

# Type hints for bpy (not available outside Blender)
try:
    import bpy
    import mathutils
    BPY_AVAILABLE = True
except ImportError:
    BPY_AVAILABLE = False
    bpy = None
    mathutils = None


def check_bpy_available():
    """Ensure bpy is available."""
    if not BPY_AVAILABLE:
        raise RuntimeError(
            "This module must be run inside Blender's Python environment. "
            "Use the ProductRenderer class to execute rendering."
        )


class BlenderScene:
    """
    Manages Blender scene setup for product rendering.

    This class provides methods to create and configure a complete
    rendering scene including lighting, camera, and product plane.
    """

    def __init__(self):
        """Initialize the Blender scene manager."""
        check_bpy_available()
        self.scene = bpy.context.scene
        self.product_plane: Optional[Any] = None
        self.camera: Optional[Any] = None
        self.lights: list[Any] = []

    def clear_scene(self):
        """Remove all objects from the scene."""
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)

        # Clear orphan data
        for block in bpy.data.meshes:
            if block.users == 0:
                bpy.data.meshes.remove(block)
        for block in bpy.data.materials:
            if block.users == 0:
                bpy.data.materials.remove(block)
        for block in bpy.data.textures:
            if block.users == 0:
                bpy.data.textures.remove(block)
        for block in bpy.data.images:
            if block.users == 0:
                bpy.data.images.remove(block)

    def create_product_plane(
        self,
        image_path: str,
        scale: float = 1.0,
        location: tuple[float, float, float] = (0, 0, 0),
    ) -> Any:
        """
        Create a plane with the product image as texture.

        Args:
            image_path: Path to the product image (with transparent background)
            scale: Scale multiplier for the plane
            location: Position of the plane in 3D space

        Returns:
            The created plane object
        """
        # Load the image
        img = bpy.data.images.load(image_path)
        img_width, img_height = img.size

        # Calculate aspect ratio
        aspect_ratio = img_width / img_height

        # Create plane with correct aspect ratio
        bpy.ops.mesh.primitive_plane_add(
            size=2,
            enter_editmode=False,
            align='WORLD',
            location=location,
        )

        plane = bpy.context.active_object
        plane.name = "ProductPlane"

        # Scale to match image aspect ratio
        if aspect_ratio > 1:
            plane.scale = (scale * aspect_ratio, scale, 1)
        else:
            plane.scale = (scale, scale / aspect_ratio, 1)

        # Apply scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

        # Rotate to face camera (stand upright)
        plane.rotation_euler = (math.radians(90), 0, 0)

        # Create material with image texture
        material = self._create_product_material(img, f"ProductMaterial")
        plane.data.materials.append(material)

        self.product_plane = plane
        return plane

    def _create_product_material(self, image: Any, name: str) -> Any:
        """
        Create a material with the product image as texture.

        Uses principled BSDF with proper alpha handling for transparency.
        """
        material = bpy.data.materials.new(name=name)
        material.use_nodes = True
        material.blend_method = 'BLEND'  # Enable alpha blending
        material.shadow_method = 'CLIP'  # Proper shadow casting

        nodes = material.node_tree.nodes
        links = material.node_tree.links

        # Clear default nodes
        nodes.clear()

        # Create nodes
        output_node = nodes.new(type='ShaderNodeOutputMaterial')
        output_node.location = (400, 0)

        principled_node = nodes.new(type='ShaderNodeBsdfPrincipled')
        principled_node.location = (0, 0)

        texture_node = nodes.new(type='ShaderNodeTexImage')
        texture_node.location = (-400, 0)
        texture_node.image = image

        # Connect nodes
        links.new(texture_node.outputs['Color'], principled_node.inputs['Base Color'])
        links.new(texture_node.outputs['Alpha'], principled_node.inputs['Alpha'])
        links.new(principled_node.outputs['BSDF'], output_node.inputs['Surface'])

        # Adjust material properties for product rendering
        principled_node.inputs['Roughness'].default_value = 0.4
        principled_node.inputs['Specular IOR Level'].default_value = 0.5

        return material

    def setup_camera(
        self,
        location: tuple[float, float, float] = (0, -3, 1.5),
        rotation: tuple[float, float, float] = (1.2, 0, 0),
        focal_length: float = 50.0,
        dof_enabled: bool = False,
        dof_focus_distance: float = 3.0,
        dof_aperture: float = 2.8,
    ) -> Any:
        """
        Set up the camera for rendering.

        Args:
            location: Camera position (x, y, z)
            rotation: Camera rotation in radians (x, y, z)
            focal_length: Lens focal length in mm
            dof_enabled: Enable depth of field
            dof_focus_distance: Distance to focus point
            dof_aperture: F-stop value

        Returns:
            The camera object
        """
        bpy.ops.object.camera_add(location=location, rotation=rotation)
        camera = bpy.context.active_object
        camera.name = "ProductCamera"

        # Set camera data
        camera.data.lens = focal_length
        camera.data.sensor_width = 36  # Full frame sensor

        # Depth of field
        if dof_enabled:
            camera.data.dof.use_dof = True
            camera.data.dof.focus_distance = dof_focus_distance
            camera.data.dof.aperture_fstop = dof_aperture

        # Set as active camera
        self.scene.camera = camera
        self.camera = camera

        return camera

    def setup_three_point_lighting(
        self,
        intensity_multiplier: float = 1.0,
    ) -> list[Any]:
        """
        Create a professional three-point lighting setup.

        - Key Light: Main light source (front-right)
        - Fill Light: Softens shadows (front-left)
        - Back Light: Creates separation from background (behind)

        Args:
            intensity_multiplier: Multiplier for all light intensities

        Returns:
            List of created light objects
        """
        lights = []

        # Key Light - Main light, brightest, front-right
        key_light = self._create_area_light(
            name="Key_Light",
            location=(2.0, -2.0, 3.0),
            rotation=(math.radians(50), 0, math.radians(45)),
            energy=200.0 * intensity_multiplier,
            color=(1.0, 0.98, 0.95),  # Slightly warm
            size=3.0,
        )
        lights.append(key_light)

        # Fill Light - Softer, front-left
        fill_light = self._create_area_light(
            name="Fill_Light",
            location=(-2.5, -1.5, 2.0),
            rotation=(math.radians(55), 0, math.radians(-35)),
            energy=80.0 * intensity_multiplier,
            color=(0.95, 0.97, 1.0),  # Slightly cool
            size=4.0,
        )
        lights.append(fill_light)

        # Back Light - Creates rim/separation
        back_light = self._create_area_light(
            name="Back_Light",
            location=(0.0, 2.5, 2.5),
            rotation=(math.radians(-45), 0, 0),
            energy=120.0 * intensity_multiplier,
            color=(1.0, 1.0, 1.0),
            size=2.5,
        )
        lights.append(back_light)

        self.lights = lights
        return lights

    def _create_area_light(
        self,
        name: str,
        location: tuple[float, float, float],
        rotation: tuple[float, float, float],
        energy: float,
        color: tuple[float, float, float],
        size: float,
    ) -> Any:
        """Create an area light with specified parameters."""
        bpy.ops.object.light_add(
            type='AREA',
            location=location,
            rotation=rotation,
        )
        light = bpy.context.active_object
        light.name = name

        light.data.energy = energy
        light.data.color = color
        light.data.size = size
        light.data.shape = 'SQUARE'

        return light

    def setup_world(
        self,
        use_transparent: bool = True,
        background_color: tuple[float, float, float] = (0.05, 0.05, 0.05),
    ):
        """
        Configure world/environment settings.

        Args:
            use_transparent: Use transparent background (for compositing)
            background_color: Background color if not transparent
        """
        world = self.scene.world
        if world is None:
            world = bpy.data.worlds.new("World")
            self.scene.world = world

        world.use_nodes = True
        nodes = world.node_tree.nodes
        links = world.node_tree.links

        # Clear existing nodes
        nodes.clear()

        # Create nodes
        output = nodes.new(type='ShaderNodeOutputWorld')
        output.location = (300, 0)

        background = nodes.new(type='ShaderNodeBackground')
        background.location = (0, 0)
        background.inputs['Color'].default_value = (*background_color, 1.0)
        background.inputs['Strength'].default_value = 0.1

        links.new(background.outputs['Background'], output.inputs['Surface'])

        # Set film transparency for transparent background
        self.scene.render.film_transparent = use_transparent

    def configure_render_settings(
        self,
        width: int = 1080,
        height: int = 1920,
        engine: str = "CYCLES",
        samples: int = 128,
        use_denoising: bool = True,
        device: str = "AUTO",
        output_format: str = "PNG",
        color_depth: int = 8,
    ):
        """
        Configure render engine and output settings.

        Args:
            width: Output image width
            height: Output image height
            engine: Render engine (CYCLES or BLENDER_EEVEE_NEXT)
            samples: Number of samples (for Cycles)
            use_denoising: Enable denoising
            device: Compute device (AUTO, CPU, GPU)
            output_format: Output format (PNG, JPEG, etc.)
            color_depth: Color bit depth (8 or 16)
        """
        render = self.scene.render

        # Resolution
        render.resolution_x = width
        render.resolution_y = height
        render.resolution_percentage = 100

        # Engine
        self.scene.render.engine = engine

        if engine == "CYCLES":
            cycles = self.scene.cycles

            # Samples
            cycles.samples = samples
            cycles.preview_samples = min(32, samples)

            # Denoising
            cycles.use_denoising = use_denoising
            if use_denoising:
                cycles.denoiser = 'OPENIMAGEDENOISE'

            # Device
            cycles.device = 'GPU' if device in ('GPU', 'AUTO') else 'CPU'

            # Try to enable GPU if available
            if device in ('GPU', 'AUTO'):
                self._configure_gpu()

            # Adaptive sampling
            cycles.use_adaptive_sampling = True
            cycles.adaptive_threshold = 0.01

        elif engine == "BLENDER_EEVEE_NEXT":
            eevee = self.scene.eevee

            # Quality settings
            eevee.taa_render_samples = samples
            eevee.taa_samples = min(16, samples)

        # Output format
        render.image_settings.file_format = output_format

        if output_format == "PNG":
            render.image_settings.color_mode = 'RGBA'
            render.image_settings.color_depth = str(color_depth)
            render.image_settings.compression = 15

        elif output_format == "JPEG":
            render.image_settings.color_mode = 'RGB'
            render.image_settings.quality = 95

    def _configure_gpu(self):
        """Configure GPU rendering if available."""
        try:
            preferences = bpy.context.preferences
            cycles_prefs = preferences.addons['cycles'].preferences

            # Try CUDA first, then OptiX, then HIP, then Metal
            for compute_type in ['OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI']:
                try:
                    cycles_prefs.compute_device_type = compute_type
                    cycles_prefs.get_devices()

                    # Enable all available devices
                    for device in cycles_prefs.devices:
                        device.use = True

                    break
                except:
                    continue

        except Exception:
            # Fall back to CPU if GPU config fails
            pass

    def render_to_file(self, output_path: str):
        """
        Render the scene and save to file.

        Args:
            output_path: Path to save the rendered image
        """
        self.scene.render.filepath = output_path
        bpy.ops.render.render(write_still=True)


def setup_product_scene(
    image_path: str,
    output_path: str,
    width: int = 1080,
    height: int = 1920,
    samples: int = 128,
    engine: str = "CYCLES",
    camera_location: tuple[float, float, float] = (0, -3, 1.5),
    camera_rotation: tuple[float, float, float] = (1.2, 0, 0),
    light_intensity: float = 1.0,
    transparent_background: bool = True,
):
    """
    Complete scene setup and render function.

    This is the main entry point when running inside Blender.
    Called by the renderer module via subprocess.

    Args:
        image_path: Path to the product image
        output_path: Path to save the rendered image
        width: Output width
        height: Output height
        samples: Render samples
        engine: Render engine
        camera_location: Camera position
        camera_rotation: Camera rotation (radians)
        light_intensity: Light intensity multiplier
        transparent_background: Use transparent background
    """
    scene = BlenderScene()

    # Clear and set up scene
    scene.clear_scene()

    # Create product plane
    scene.create_product_plane(image_path, scale=1.0)

    # Set up camera
    scene.setup_camera(
        location=camera_location,
        rotation=camera_rotation,
    )

    # Set up lighting
    scene.setup_three_point_lighting(intensity_multiplier=light_intensity)

    # Configure world
    scene.setup_world(use_transparent=transparent_background)

    # Configure render settings
    scene.configure_render_settings(
        width=width,
        height=height,
        engine=engine,
        samples=samples,
    )

    # Render
    scene.render_to_file(output_path)


# Entry point when running as Blender script
if __name__ == "__main__":
    import sys

    # Parse command line arguments passed after "--"
    # Usage: blender --background --python scene.py -- <args>
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []

    if len(argv) >= 2:
        import json

        image_path = argv[0]
        output_path = argv[1]

        # Optional config as JSON
        config = {}
        if len(argv) >= 3:
            config = json.loads(argv[2])

        setup_product_scene(
            image_path=image_path,
            output_path=output_path,
            width=config.get("width", 1080),
            height=config.get("height", 1920),
            samples=config.get("samples", 128),
            engine=config.get("engine", "CYCLES"),
            camera_location=tuple(config.get("camera_location", [0, -3, 1.5])),
            camera_rotation=tuple(config.get("camera_rotation", [1.2, 0, 0])),
            light_intensity=config.get("light_intensity", 1.0),
            transparent_background=config.get("transparent_background", True),
        )
    else:
        print("Usage: blender --background --python scene.py -- <image_path> <output_path> [config_json]")
