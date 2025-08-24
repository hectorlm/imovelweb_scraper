#!/usr/bin/env python3
"""
ImovelWeb Scraper Main Script

This script scrapes property listings from ImovelWeb for Curitiba, PR.
Supports scraping both houses (casas) and apartments (apartamentos).

Usage:
    python main.py -pt apartamentos
    python main.py -pt casas
"""

import argparse
import os
import sys
from pathlib import Path
from src.crawler import crawler


def get_args():
    """
    Parse command line arguments.
    
    Returns:
        argparse.Namespace: Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description="Scrape property listings from ImovelWeb for Curitiba, PR",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py -pt apartamentos    # Scrape apartments
  python main.py -pt casas          # Scrape houses
        """
    )

    parser.add_argument(
        "-pt", "--property-type",
        dest="property_type",
        help="Type of property to scrape",
        choices=["casas", "apartamentos"],
        required=True,
        metavar="TYPE"
    )
    
    parser.add_argument(
        "-o", "--output",
        dest="output_filename", 
        help="Output filename (without extension)",
        default=None,
        metavar="FILENAME"
    )

    return parser.parse_args()


def main():
    """Main function to orchestrate the scraping process."""
    try:
        # Parse command line arguments
        args = get_args()
        
        # Set default filename if not provided
        output_filename = args.output_filename or args.property_type
        
        # Create data directory if it doesn't exist
        data_dir = Path("data")
        data_dir.mkdir(exist_ok=True)
        
        print(f"Starting scraper for {args.property_type}...")
        print(f"Output will be saved to: data/{output_filename}.csv")
        
        # Run the crawler
        if crawler(args.property_type, output_filename):
            print("Crawler failed.")
        else:
            print(f"Scraping completed successfully!")
            print(f"Data saved to: data/{output_filename}.csv")

    except KeyboardInterrupt:
        print("\nScraping interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"Error during scraping: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()