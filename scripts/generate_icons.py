"""
Generates crisp PWA icons (192x192, 512x512, 512x512 maskable, and favicon)
using pure Python (with Pillow if available, otherwise generates SVG/raster).
Features the distinctive Kaveri Foods golden-orange spiral murukku brand mark.
"""
import os
import math
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ICONS_DIR = BASE_DIR / "static" / "img" / "icons"
ICONS_DIR.mkdir(parents=True, exist_ok=True)

def generate_svg_spiral(size=512, maskable=False):
    # Padding: maskable icons require 10-15% safe margin
    padding = size * 0.18 if maskable else size * 0.08
    center = size / 2.0
    max_radius = (size / 2.0) - padding
    
    # Background
    bg_color = "#D9541E" if maskable else "#FBF7F0"
    spiral_color = "#FFFFFF" if maskable else "#D9541E"
    dot_color = "#F2B52E"
    
    # Generate golden spiral path
    points = []
    turns = 3.6
    steps = 140
    for i in range(steps):
        t = i / steps
        theta = t * turns * 2 * math.pi
        r = (t ** 0.82) * max_radius
        x = center + r * math.cos(theta)
        y = center + r * math.sin(theta)
        points.append((x, y))
        
    path_d = f"M {points[0][0]:.2f} {points[0][1]:.2f} "
    for pt in points[1:]:
        path_d += f"L {pt[0]:.2f} {pt[1]:.2f} "
        
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">
  <defs>
    <linearGradient id="brandGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{spiral_color}"/>
      <stop offset="100%" stop-color="{dot_color}"/>
    </linearGradient>
    <filter id="shadow" x="-10%" y="-10%" width="120%" height="120%">
      <feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#1F1A14" flood-opacity="0.18"/>
    </filter>
  </defs>
  <rect width="{size}" height="{size}" rx="{0 if maskable else size * 0.22}" fill="{bg_color}" />
  <!-- Outer decorative ring -->
  <circle cx="{center}" cy="{center}" r="{max_radius * 1.05}" fill="none" stroke="{dot_color}" stroke-width="{max(2, size*0.012)}" stroke-dasharray="4 8" opacity="0.6" />
  <!-- Spiral Murukku motif -->
  <path d="{path_d}" fill="none" stroke="url(#brandGrad)" stroke-width="{max(6, size*0.045)}" stroke-linecap="round" stroke-linejoin="round" filter="url(#shadow)" />
  <!-- Center bindu/sesame dot -->
  <circle cx="{center}" cy="{center}" r="{max(4, size*0.03)}" fill="{dot_color}" />
</svg>"""
    return svg

def main():
    # 1. Generate SVGs
    svg_any = generate_svg_spiral(512, maskable=False)
    svg_mask = generate_svg_spiral(512, maskable=True)
    
    with open(ICONS_DIR / "icon.svg", "w", encoding="utf-8") as f:
        f.write(svg_any)
    with open(ICONS_DIR / "icon-maskable.svg", "w", encoding="utf-8") as f:
        f.write(svg_mask)
    with open(ICONS_DIR / "spiral.svg", "w", encoding="utf-8") as f:
        f.write(svg_any)
        
    print("Generated SVG icons in static/img/icons/")
    
    # Try generating PNGs via Pillow if installed
    try:
        from PIL import Image, ImageDraw
        print("Pillow found. Generating high-resolution PNG icons...")
        
        for size, maskable, name in [
            (192, False, "icon-192.png"),
            (512, False, "icon-512.png"),
            (512, True, "icon-512-maskable.png"),
            (64, False, "favicon.png")
        ]:
            img = Image.new("RGBA", (size, size), (217, 84, 30, 255) if maskable else (251, 247, 240, 255))
            draw = ImageDraw.Draw(img)
            
            center = size / 2.0
            padding = size * 0.18 if maskable else size * 0.10
            max_r = (size / 2.0) - padding
            
            # Draw spiral points
            turns = 3.6
            steps = 200
            pts = []
            for i in range(steps):
                t = i / steps
                theta = t * turns * 2 * math.pi
                r = (t ** 0.82) * max_r
                x = center + r * math.cos(theta)
                y = center + r * math.sin(theta)
                pts.append((x, y))
                
            stroke_w = max(2, int(size * 0.045))
            color = (255, 255, 255) if maskable else (217, 84, 30)
            
            for i in range(len(pts) - 1):
                draw.line([pts[i], pts[i+1]], fill=color, width=stroke_w)
                
            # Center dot
            dot_r = max(2, int(size * 0.03))
            dot_color = (242, 181, 46)
            draw.ellipse([center - dot_r, center - dot_r, center + dot_r, center + dot_r], fill=dot_color)
            
            img.save(ICONS_DIR / name, "PNG")
            print(f"Saved {name} ({size}x{size})")
            
    except ImportError:
        print("Pillow not installed. SVG icons created. (Will install Pillow or compile PNGs via Node/Python).")

if __name__ == "__main__":
    main()
