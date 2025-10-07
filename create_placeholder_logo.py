#!/usr/bin/env python3
"""
Script to create a placeholder company logo for testing.
Replace this with your actual company logo file.
"""

from PIL import Image, ImageDraw, ImageFont
import os

def create_placeholder_logo():
    # Create a 300x100 image with transparent background
    width, height = 300, 100
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Draw a simple logo placeholder
    # Background rectangle
    draw.rectangle([10, 10, width-10, height-10], 
                  fill=(70, 130, 180, 200), 
                  outline=(255, 255, 255, 255), 
                  width=2)
    
    # Add company text
    try:
        # Try to use a nice font
        font = ImageFont.truetype("arial.ttf", 24)
    except:
        # Fallback to default font
        font = ImageFont.load_default()
    
    # Company name text
    company_text = "COMPANY"
    text_bbox = draw.textbbox((0, 0), company_text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]
    
    # Center the text
    x = (width - text_width) // 2
    y = (height - text_height) // 2 - 5
    
    draw.text((x, y), company_text, fill=(255, 255, 255, 255), font=font)
    
    # Add subtitle
    try:
        small_font = ImageFont.truetype("arial.ttf", 12)
    except:
        small_font = ImageFont.load_default()
    
    subtitle = "Medical Imaging Solutions"
    sub_bbox = draw.textbbox((0, 0), subtitle, font=small_font)
    sub_width = sub_bbox[2] - sub_bbox[0]
    
    sub_x = (width - sub_width) // 2
    sub_y = y + text_height + 5
    
    draw.text((sub_x, sub_y), subtitle, fill=(200, 200, 200, 255), font=small_font)
    
    # Save the logo
    logo_path = os.path.join('static', 'images', 'company_logo.png')
    img.save(logo_path, 'PNG')
    print(f"Placeholder logo created at: {logo_path}")
    print("Replace this file with your actual company logo.")

if __name__ == "__main__":
    create_placeholder_logo()