#!/usr/bin/env python3
"""
Test Script for ImovelWeb Page Scraper

This script loads HTML files from the 'htmls' folder and tests the page_scraper function
to help debug and improve the scraping logic.

Usage:
    python test_scraper.py                    # Test all HTML files
    python test_scraper.py page_1.html        # Test specific file
    python test_scraper.py --interactive      # Interactive mode
"""

import argparse
import os
import sys
from pathlib import Path
import pandas as pd
from datetime import datetime

import src.extractors as ext
from src.scraper import page_scraper

def load_html_file(file_path):
    """
    Load HTML content from a file.
    
    Args:
        file_path (str): Path to HTML file
        
    Returns:
        str: HTML content or None if failed
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"📂 Loaded {file_path} ({len(content):,} characters)")
        return content
    except Exception as e:
        print(f"❌ Error loading {file_path}: {e}")
        return None


def test_single_file(html_file, output_dir="test_results"):
    """
    Test the scraper on a single HTML file.
    
    Args:
        html_file (str): Path to HTML file
        output_dir (str): Directory to save results
        
    Returns:
        pd.DataFrame: Scraped data or None if failed
    """
    print(f"\n{'='*60}")
    print(f"🧪 Testing: {html_file}")
    print(f"{'='*60}")
    
    # Load HTML content
    html_content = load_html_file(html_file)
    if not html_content:
        return None
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        # Test the scraper
        start_time = datetime.now()
        
        # Use fake URL since we're testing with local content
        fake_url = f"https://www.imovelweb.com.br/test-{Path(html_file).stem}.html"
        
        # Run the scraper
        df = page_scraper(fake_url, html_content=html_content)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Display results
        print(f"\n📊 Results Summary:")
        print(f"⏱️  Processing time: {duration:.2f} seconds")
        print(f"📋 Properties found: {len(df)}")
        
        if len(df) > 0:
            print(f"\n📈 Data Quality Check:")
            
            # Check for missing data
            missing_data = df.isnull().sum()
            print("Missing values per column:")
            for col, missing in missing_data.items():
                if missing > 0:
                    print(f"  ❌ {col}: {missing}/{len(df)} missing")
                else:
                    print(f"  ✅ {col}: Complete")
            
            # Show data types
            print(f"\n📝 Data Types:")
            for col, dtype in df.dtypes.items():
                print(f"  {col}: {dtype}")
            
            # Show sample data
            print(f"\n🔍 Sample Data (first 3 rows):")
            pd.set_option('display.max_columns', None)
            pd.set_option('display.width', None)
            pd.set_option('display.max_colwidth', 50)
            print(df.head(3).to_string(index=False))
            
            # Save results
            filename = Path(html_file).stem
            csv_path = Path(output_dir) / f"{filename}_test_results.csv"
            df.to_csv(csv_path, index=False, encoding='utf-8')
            print(f"\n💾 Results saved to: {csv_path}")
            
            # Generate detailed report
            report_path = Path(output_dir) / f"{filename}_test_report.txt"
            generate_detailed_report(df, html_file, report_path, duration)
            print(f"📄 Detailed report: {report_path}")
            
        else:
            print("⚠️  No properties were extracted. Check your HTML structure and extractors.")
            
        return df
        
    except Exception as e:
        print(f"💥 Error during scraping: {e}")
        import traceback
        traceback.print_exc()
        return None


def generate_detailed_report(df, html_file, report_path, duration):
    """Generate a detailed test report."""
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(f"ImovelWeb Scraper Test Report\n")
        f.write(f"=" * 50 + "\n\n")
        f.write(f"Test File: {html_file}\n")
        f.write(f"Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Processing Time: {duration:.2f} seconds\n")
        f.write(f"Properties Extracted: {len(df)}\n\n")
        
        if len(df) > 0:
            f.write("Data Summary:\n")
            f.write("-" * 20 + "\n")
            f.write(df.describe(include='all').to_string())
            f.write("\n\n")
            
            f.write("Missing Data Analysis:\n")
            f.write("-" * 25 + "\n")
            missing = df.isnull().sum()
            for col, count in missing.items():
                percentage = (count / len(df)) * 100
                f.write(f"{col}: {count}/{len(df)} ({percentage:.1f}%) missing\n")
            f.write("\n")
            
            f.write("Sample Data:\n")
            f.write("-" * 15 + "\n")
            f.write(df.head(10).to_string(index=False))
        else:
            f.write("No data extracted - check extractors and HTML structure\n")


def list_html_files():
    """List all HTML files in the htmls directory."""
    html_dir = Path("htmls")
    if not html_dir.exists():
        print(f"❌ Directory 'htmls' not found. Current directory: {os.getcwd()}")
        return []
    
    html_files = list(html_dir.glob("*.html"))
    print(f"📁 Found {len(html_files)} HTML files in 'htmls' directory:")
    for i, file in enumerate(html_files, 1):
        size = file.stat().st_size
        print(f"  {i}. {file.name} ({size:,} bytes)")
    
    return html_files


def interactive_mode():
    """Run in interactive mode for testing specific files."""
    html_files = list_html_files()
    if not html_files:
        return
    
    while True:
        print(f"\n🎮 Interactive Testing Mode")
        print(f"Choose an option:")
        print(f"  0. Exit")
        print(f"  1. Test all files")
        for i, file in enumerate(html_files, 2):
            print(f"  {i}. Test {file.name}")
        
        try:
            choice = int(input("\nEnter your choice: "))
            
            if choice == 0:
                print("👋 Goodbye!")
                break
            elif choice == 1:
                test_all_files(html_files)
            elif 2 <= choice <= len(html_files) + 1:
                selected_file = html_files[choice - 2]
                test_single_file(selected_file)
            else:
                print("❌ Invalid choice. Please try again.")
                
        except ValueError:
            print("❌ Please enter a valid number.")
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break


def test_all_files(html_files=None):
    """Test all HTML files in the htmls directory."""
    if html_files is None:
        html_files = list_html_files()
    
    if not html_files:
        return
    
    print(f"\n🚀 Testing all {len(html_files)} files...")
    
    results = []
    for file in html_files:
        df = test_single_file(file)
        results.append({
            'file': file.name,
            'success': df is not None,
            'properties_count': len(df) if df is not None else 0
        })
    
    # Summary report
    print(f"\n📊 Overall Test Summary:")
    print(f"{'='*60}")
    
    successful = sum(1 for r in results if r['success'])
    total_properties = sum(r['properties_count'] for r in results)
    
    print(f"✅ Successful tests: {successful}/{len(results)}")
    print(f"🏠 Total properties extracted: {total_properties}")
    print(f"\nDetailed Results:")
    
    for result in results:
        status = "✅" if result['success'] else "❌"
        print(f"  {status} {result['file']}: {result['properties_count']} properties")


def argparse_main():
    """Main function to handle command line arguments."""
    parser = argparse.ArgumentParser(
        description="Test the ImovelWeb page scraper with saved HTML files",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        'filename', 
        nargs='?', 
        help='Specific HTML file to test (e.g., page_1.html)'
    )
    
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='Run in interactive mode'
    )
    
    parser.add_argument(
        '--all', '-a',
        action='store_true',
        help='Test all HTML files'
    )

    return parser.parse_args()


def main():
    """Main function to run tests."""

    args = argparse_main()
    print("🔬 ImovelWeb Scraper Test Suite")
    print("=" * 40)
    
    # Check if we're in the right directory
    if not Path("htmls").exists():
        print("❌ 'htmls' directory not found.")
        print("Make sure you're running this script from the project root directory.")
        return
    
    if args.interactive:
        interactive_mode()
    elif args.all:
        test_all_files()
    elif args.filename:
        html_path = Path("htmls") / args.filename
        if html_path.exists():
            test_single_file(html_path)
        else:
            print(f"❌ File not found: {html_path}")
            print("Available files:")
            list_html_files()
    else:
        # Default: show available files and run interactive mode
        list_html_files()
        print("\nRun with --help for usage options, or use --interactive for guided testing.")


if __name__ == "__main__":
    main()
