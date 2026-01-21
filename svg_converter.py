#!/usr/bin/env python3

# File: svg_converter.py
# Author: Hadi Cahyadi <cumulus13@gmail.com>
# Date: 2026-01-22
# Description: SVG to Image Converter, Converts SVG files to PNG, JPG, or ICO format with custom dimensions
# License: MIT

"""
SVG to Image Converter
Converts SVG files to PNG, JPG, or ICO format with custom dimensions
"""

import argparse
import os
import sys
from pathlib import Path
try:
    from rchf import CustomRichHelpFormatter
except:
    CustomRichHelpFormatter = argparse.RawTextHelpFormatter

try:
    import cairosvg
    from PIL import Image
    import io
except ImportError as e:
    print(f"Error: Missing required library - {e}")
    print("\nPlease install required packages:")
    print("pip install cairosvg pillow")
    sys.exit(1)


def get_svg_dimensions(svg_path):
    """Extract width and height from SVG file"""
    try:
        import xml.etree.ElementTree as ET
        tree = ET.parse(svg_path)
        root = tree.getroot()
        
        width = root.get('width')
        height = root.get('height')
        
        if width and height:
            # Remove units if present
            width = float(''.join(c for c in width if c.isdigit() or c == '.'))
            height = float(''.join(c for c in height if c.isdigit() or c == '.'))
            return width, height
        
        # Try viewBox
        viewbox = root.get('viewBox')
        if viewbox:
            parts = viewbox.split()
            if len(parts) == 4:
                return float(parts[2]), float(parts[3])
    except:
        pass
    
    return None, None


def convert_svg(input_file, output_file, ext, width, height, auto_aspect):
    """Convert SVG to specified format"""
    
    # Get original SVG dimensions if needed
    orig_width, orig_height = get_svg_dimensions(input_file)
    
    # Calculate dimensions with aspect ratio
    if auto_aspect and orig_width and orig_height:
        aspect_ratio = orig_width / orig_height
        
        if width and not height:
            height = int(width / aspect_ratio)
        elif height and not width:
            width = int(height * aspect_ratio)
        elif not width and not height:
            width, height = int(orig_width), int(orig_height)
    else:
        # Default dimensions if not specified
        if not width:
            width = int(orig_width) if orig_width else 512
        if not height:
            height = int(orig_height) if orig_height else 512
    
    print(f"Converting {input_file} to {ext.upper()} ({width}x{height})...")
    
    try:
        # Convert SVG to PNG in memory
        png_data = cairosvg.svg2png(
            url=input_file,
            output_width=width,
            output_height=height
        )
        
        # Open with PIL
        img = Image.open(io.BytesIO(png_data))
        
        if ext == 'ico':
            # Generate ICO with multiple sizes
            base_name = os.path.splitext(output_file)[0]
            ico_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
            
            images = []
            for size in ico_sizes:
                # Convert each size
                png_bytes = cairosvg.svg2png(
                    url=input_file,
                    output_width=size[0],
                    output_height=size[1]
                )
                images.append(Image.open(io.BytesIO(png_bytes)))
            
            # Save as ICO
            ico_output = f"{base_name}.ico"
            images[0].save(
                ico_output,
                format='ICO',
                sizes=[img.size for img in images],
                append_images=images[1:]
            )
            print(f"✓ Successfully created: {ico_output}")
            print(f"  ICO sizes: {', '.join([f'{s[0]}x{s[1]}' for s in ico_sizes])}")
            
        elif ext == 'jpg' or ext == 'jpeg':
            # Convert RGBA to RGB for JPEG
            if img.mode == 'RGBA':
                rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                rgb_img.paste(img, mask=img.split()[3])
                img = rgb_img
            
            img.save(output_file, 'JPEG', quality=95)
            print(f"✓ Successfully created: {output_file}")
            
        elif ext == 'png':
            img.save(output_file, 'PNG')
            print(f"✓ Successfully created: {output_file}")
            
        else:
            print(f"Error: Unsupported format '{ext}'")
            return False
            
        return True
        
    except Exception as e:
        print(f"Error during conversion: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Convert SVG files to PNG, JPG, or ICO format',
        formatter_class=CustomRichHelpFormatter,
        prog='svg-converter',
        epilog="""
Examples:
  svg-converter logo.svg -o output.png
  svg-converter icon.svg -e ico -W 256 -H 256
  svg-converter image.svg -o result.jpg -W 1920 -a
  svg-converter graphic.svg -e png -H 1080 -a
        """
    )
    
    parser.add_argument('FILE', help='Input SVG file', nargs='?')
    parser.add_argument('-o', '--output', dest='output', 
                       help='Output file name (auto-detects extension if -e not specified)')
    parser.add_argument('-e', '--extension', dest='ext', 
                       choices=['png', 'jpg', 'jpeg', 'ico'],
                       help='Output format: png, jpg, or ico')
    parser.add_argument('-W', '--width', type=int, 
                       help='Output width in pixels')
    parser.add_argument('-H', '--height', type=int, 
                       help='Output height in pixels')
    parser.add_argument('-a', '--auto-aspect', action='store_true',
                       help='Maintain aspect ratio (auto-calculate missing dimension)')
    
    args = parser.parse_args()
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)
    
    # Check if input file exists
    if not os.path.exists(args.FILE):   
        print(f"Error: Input file '{args.FILE}' not found")
        sys.exit(1)
    
    # Determine output extension
    if args.ext:
        ext = args.ext.lower()
    elif args.output:
        ext = os.path.splitext(args.output)[1].lstrip('.').lower()
        if ext not in ['png', 'jpg', 'jpeg', 'ico']:
            print("Error: Could not detect valid extension from output filename")
            print("Please specify format with -e option")
            sys.exit(1)
    else:
        # Default to PNG
        ext = 'png'
    
    # Determine output filename
    if args.output:
        output_file = args.output
        # Ensure correct extension
        if not output_file.lower().endswith(f'.{ext}'):
            base = os.path.splitext(output_file)[0]
            output_file = f"{base}.{ext}"
    else:
        # Use input filename with new extension
        base = os.path.splitext(args.FILE)[0]
        output_file = f"{base}.{ext}"
    
    # Convert
    success = convert_svg(
        args.FILE, 
        output_file, 
        ext,
        args.width,
        args.height,
        args.auto_aspect
    )
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()