"""
Command-line interface for RenderHouse Studio.

Provides a user-friendly CLI for product rendering operations.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

from renderhouse import __version__
from renderhouse.config import RenderConfig, OutputFormat, LightingPreset
from renderhouse.renderer import ProductRenderer, RenderError


def setup_logging(verbose: bool = False, quiet: bool = False):
    """Configure logging based on verbosity settings."""
    if quiet:
        level = logging.ERROR
    elif verbose:
        level = logging.DEBUG
    else:
        level = logging.INFO

    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%H:%M:%S",
    )


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    parser = argparse.ArgumentParser(
        prog="renderhouse",
        description="RenderHouse Studio - Professional Product Rendering",
        epilog="Example: renderhouse render product.jpg -o output.png --width 1080 --height 1920",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output",
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Suppress non-error output",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Render command
    render_parser = subparsers.add_parser(
        "render",
        help="Render a product image",
        description="Render a product image with professional lighting",
    )
    _add_render_arguments(render_parser)

    # Batch command
    batch_parser = subparsers.add_parser(
        "batch",
        help="Render multiple images",
        description="Batch render multiple product images",
    )
    _add_batch_arguments(batch_parser)

    # Preview command
    preview_parser = subparsers.add_parser(
        "preview",
        help="Generate quick preview",
        description="Generate a quick preview with reduced quality",
    )
    _add_render_arguments(preview_parser)

    # Remove background command
    rembg_parser = subparsers.add_parser(
        "rembg",
        help="Remove background only",
        description="Remove background from image without rendering",
    )
    _add_rembg_arguments(rembg_parser)

    return parser


def _add_render_arguments(parser: argparse.ArgumentParser):
    """Add common render arguments to a parser."""
    parser.add_argument(
        "input",
        type=str,
        help="Input product image path",
    )

    parser.add_argument(
        "-o", "--output",
        type=str,
        help="Output file path (auto-generated if not specified)",
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="output",
        help="Output directory (default: output)",
    )

    # Resolution presets
    resolution_group = parser.add_mutually_exclusive_group()
    resolution_group.add_argument(
        "--instagram-story",
        action="store_true",
        help="Use Instagram story dimensions (1080x1920)",
    )
    resolution_group.add_argument(
        "--instagram-post",
        action="store_true",
        help="Use Instagram post dimensions (1080x1080)",
    )
    resolution_group.add_argument(
        "--custom-resolution",
        type=str,
        metavar="WxH",
        help="Custom resolution (e.g., 1200x1200)",
    )

    parser.add_argument(
        "--width",
        type=int,
        default=1080,
        help="Output width in pixels (default: 1080)",
    )

    parser.add_argument(
        "--height",
        type=int,
        default=1920,
        help="Output height in pixels (default: 1920)",
    )

    # Background removal
    parser.add_argument(
        "--no-rembg",
        action="store_true",
        help="Skip background removal",
    )

    parser.add_argument(
        "--no-alpha-matting",
        action="store_true",
        help="Disable alpha matting for background removal",
    )

    # Render engine
    parser.add_argument(
        "--engine",
        choices=["cycles", "eevee"],
        default="cycles",
        help="Render engine (default: cycles)",
    )

    parser.add_argument(
        "--samples",
        type=int,
        default=128,
        help="Render samples (default: 128)",
    )

    parser.add_argument(
        "--device",
        choices=["auto", "cpu", "gpu"],
        default="auto",
        help="Compute device (default: auto)",
    )

    # Lighting
    parser.add_argument(
        "--light-intensity",
        type=float,
        default=1.0,
        help="Light intensity multiplier (default: 1.0)",
    )

    # Output format
    parser.add_argument(
        "--format",
        choices=["png", "jpeg", "webp"],
        default="png",
        help="Output format (default: png)",
    )

    parser.add_argument(
        "--quality",
        type=int,
        default=95,
        help="Output quality for JPEG/WebP (default: 95)",
    )

    parser.add_argument(
        "--transparent",
        action="store_true",
        default=True,
        help="Use transparent background (default: True)",
    )

    parser.add_argument(
        "--no-transparent",
        action="store_true",
        help="Use solid background instead of transparent",
    )

    # Blender path
    parser.add_argument(
        "--blender-path",
        type=str,
        help="Path to Blender executable",
    )


def _add_batch_arguments(parser: argparse.ArgumentParser):
    """Add batch-specific arguments."""
    parser.add_argument(
        "inputs",
        nargs="+",
        help="Input image paths or glob patterns",
    )

    parser.add_argument(
        "-o", "--output-dir",
        type=str,
        default="output",
        help="Output directory (default: output)",
    )

    # Add common render arguments
    _add_render_arguments(parser)

    # Remove the conflicting 'input' positional argument
    for action in parser._actions:
        if action.dest == "input":
            parser._actions.remove(action)
            break


def _add_rembg_arguments(parser: argparse.ArgumentParser):
    """Add background removal arguments."""
    parser.add_argument(
        "input",
        type=str,
        help="Input image path",
    )

    parser.add_argument(
        "-o", "--output",
        type=str,
        help="Output file path",
    )

    parser.add_argument(
        "--model",
        type=str,
        default="u2net",
        help="rembg model to use (default: u2net)",
    )

    parser.add_argument(
        "--no-alpha-matting",
        action="store_true",
        help="Disable alpha matting",
    )


def build_config(args: argparse.Namespace) -> RenderConfig:
    """Build RenderConfig from command line arguments."""
    config = RenderConfig()

    # Resolution
    if getattr(args, "instagram_story", False):
        config.output.width = 1080
        config.output.height = 1920
    elif getattr(args, "instagram_post", False):
        config.output.width = 1080
        config.output.height = 1080
    elif getattr(args, "custom_resolution", None):
        try:
            w, h = args.custom_resolution.lower().split("x")
            config.output.width = int(w)
            config.output.height = int(h)
        except ValueError:
            raise ValueError(f"Invalid resolution format: {args.custom_resolution}")
    else:
        config.output.width = args.width
        config.output.height = args.height

    # Output settings
    config.output.output_dir = Path(getattr(args, "output_dir", "output"))

    format_map = {
        "png": OutputFormat.PNG,
        "jpeg": OutputFormat.JPEG,
        "webp": OutputFormat.WEBP,
    }
    config.output.format = format_map.get(args.format, OutputFormat.PNG)
    config.output.quality = getattr(args, "quality", 95)

    # Transparency
    if getattr(args, "no_transparent", False):
        config.output.transparent_background = False

    # Background removal
    config.remove_background = not getattr(args, "no_rembg", False)
    config.background_alpha_matting = not getattr(args, "no_alpha_matting", False)

    # Render engine
    engine_map = {
        "cycles": "CYCLES",
        "eevee": "BLENDER_EEVEE_NEXT",
    }
    config.engine.engine = engine_map.get(args.engine, "CYCLES")
    config.engine.samples = args.samples

    device_map = {
        "auto": "AUTO",
        "cpu": "CPU",
        "gpu": "GPU",
    }
    config.engine.device = device_map.get(args.device, "AUTO")

    # Lighting
    config.lighting.intensity_multiplier = getattr(args, "light_intensity", 1.0)

    # Blender path
    if getattr(args, "blender_path", None):
        config.blender_path = args.blender_path

    return config


def cmd_render(args: argparse.Namespace) -> int:
    """Execute render command."""
    logger = logging.getLogger(__name__)

    try:
        config = build_config(args)
        renderer = ProductRenderer(config)

        output_path = args.output
        result = renderer.render(args.input, output_path)

        print(f"Render complete: {result}")
        return 0

    except FileNotFoundError as e:
        logger.error(str(e))
        return 1
    except RenderError as e:
        logger.error(f"Render failed: {e}")
        return 1
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
        return 1
    finally:
        if 'renderer' in locals():
            renderer.cleanup()


def cmd_preview(args: argparse.Namespace) -> int:
    """Execute preview command."""
    logger = logging.getLogger(__name__)

    try:
        config = build_config(args)
        renderer = ProductRenderer(config)

        output_path = args.output
        result = renderer.preview(args.input, output_path)

        print(f"Preview complete: {result}")
        return 0

    except Exception as e:
        logger.error(f"Preview failed: {e}")
        return 1
    finally:
        if 'renderer' in locals():
            renderer.cleanup()


def cmd_batch(args: argparse.Namespace) -> int:
    """Execute batch render command."""
    logger = logging.getLogger(__name__)

    try:
        config = build_config(args)
        renderer = ProductRenderer(config)

        # Expand glob patterns
        input_paths = []
        for pattern in args.inputs:
            path = Path(pattern)
            if path.exists():
                input_paths.append(path)
            else:
                # Try glob expansion
                expanded = list(Path(".").glob(pattern))
                if expanded:
                    input_paths.extend(expanded)
                else:
                    logger.warning(f"No files matched: {pattern}")

        if not input_paths:
            logger.error("No input files found")
            return 1

        results = renderer.render_batch(input_paths, args.output_dir)

        print(f"Batch complete: {len(results)} renders")
        for path in results:
            print(f"  - {path}")

        return 0

    except Exception as e:
        logger.error(f"Batch render failed: {e}")
        return 1
    finally:
        if 'renderer' in locals():
            renderer.cleanup()


def cmd_rembg(args: argparse.Namespace) -> int:
    """Execute background removal command."""
    logger = logging.getLogger(__name__)

    try:
        from renderhouse.background import BackgroundRemover

        remover = BackgroundRemover(
            model_name=args.model,
            alpha_matting=not args.no_alpha_matting,
        )

        input_path = Path(args.input)
        if args.output:
            output_path = Path(args.output)
        else:
            output_path = input_path.parent / f"{input_path.stem}_nobg.png"

        remover.remove_background(input_path, output_path)

        print(f"Background removed: {output_path}")
        return 0

    except Exception as e:
        logger.error(f"Background removal failed: {e}")
        return 1


def main(argv: Optional[list[str]] = None) -> int:
    """Main entry point for the CLI."""
    parser = create_parser()
    args = parser.parse_args(argv)

    setup_logging(
        verbose=getattr(args, "verbose", False),
        quiet=getattr(args, "quiet", False),
    )

    if args.command is None:
        parser.print_help()
        return 0

    commands = {
        "render": cmd_render,
        "preview": cmd_preview,
        "batch": cmd_batch,
        "rembg": cmd_rembg,
    }

    cmd_func = commands.get(args.command)
    if cmd_func:
        return cmd_func(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
