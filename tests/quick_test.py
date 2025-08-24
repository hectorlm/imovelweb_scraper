#!/usr/bin/env python3
"""
Quick Test Script for ImovelWeb Scraper

Simple script to quickly test the scraper with a specific HTML file.
"""

import sys
import os
from pathlib import Path

from src.scraper import page_scraper


def quick_test(html_filename="page_1.html"):
    """Quick test of the scraper with a specific HTML file."""
    
    # Check if file exists
    html_path = Path("htmls") / html_filename
    if not html_path.exists():
        print(f"❌ File not found: {html_path}")
        
        # Show available files
        htmls_dir = Path("htmls")
        if htmls_dir.exists():
            html_files = list(htmls_dir.glob("*.html"))
            if html_files:
                print("\n📁 Available HTML files:")
                for file in html_files:
                    print(f"  - {file.name}")
            else:
                print("📁 No HTML files found in 'htmls' directory")
        else:
            print("📁 'htmls' directory not found")
        return
    
    # Load HTML content
    try:
        with open(html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        print(f"📂 Loaded {html_filename} ({len(html_content):,} characters)")
    except Exception as e:
        print(f"❌ Error loading file: {e}")
        return
    
    # Test the scraper
    try:
        print(f"\n🧪 Testing scraper...")
        
        # Run the scraper
        df = page_scraper(html_content)
        
        # Display results
        print(f"\n📊 Results:")
        print(f"🏠 Properties found: {len(df)}")
        
        if len(df) > 0:
            print(f"\n📋 Column Summary:")
            for col in df.columns:
                non_null = df[col].count()
                print(f"  {col}: {non_null}/{len(df)} values")
            
            print(f"\n🔍 First few properties:")
            # Show only specific columns: price, total_area, bedrooms, bathrooms, garage_spots
            display_cols = ['price', 'total_area', 'bedrooms', 'bathrooms', 'garage_spots']
            available_cols = [col for col in display_cols if col in df.columns]
            print(df[available_cols].head(3).to_string(index=False))
            
            # Save results
            output_file = f"test_output_{Path(html_filename).stem}.csv"
            df.to_csv(output_file, index=False, encoding='utf-8')
            print(f"\n💾 Results saved to: {output_file}")
            
        else:
            print("⚠️  No properties extracted. Check HTML structure and extractors.")
            
    except Exception as e:
        print(f"💥 Error during scraping: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Get filename from command line or use default
    if len(sys.argv) > 1:
        filename = sys.argv[1]
    else:
        filename = "page_1.html"
    
    print("🔬 Quick Scraper Test")
    print("=" * 30)
    quick_test(filename)
