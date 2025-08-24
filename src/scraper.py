from bs4 import BeautifulSoup
from collections import OrderedDict
import pandas as pd
import re
import requests
import sys

sys.path.append("functions")

try:
    import extractors as ext
except ModuleNotFoundError:
    print("Could not find the necessary functions inside their folder...")
    sys.exit()


def page_scraper(html_content):
    """
    Scrape information from HTML content and return a pandas DataFrame
    with the collected data.

    Args:
        html_content (str): HTML content to parse

    Returns:
        properties_df (DataFrame): 
            Columns:
                Name: link, dtype: str
                Name: price, dtype: float64
                Name: condo fee, dtype: float64
                Name: district, dtype: str
                Name: city, dtype: str
                Name: address, dtype: str
                Name: total_area, dtype: int64
                Name: bedrooms, dtype: int64
                Name: bathrooms, dtype: int64
                Name: garage_spots, dtype: int64
                Name: description, dtype: str
    """
    
    # Initialize the DataFrame that will receive the scraped data
    properties_df = pd.DataFrame(columns = ["link", "price", "condo fee", "district",
                                            "city", "address", "total_area", "bedrooms", "bathrooms",
                                            "garage_spots", "description"])
    
    # Parse HTML content
    soup = BeautifulSoup(html_content, "html.parser")
    print(f"📄 Parsing HTML content ({len(html_content)} characters)")

    # Get the tags containing the properties' information
    properties_raw = soup.find_all("div", {"class": "postingCard-module__posting-top"})
    print(f"🏠 Found {len(properties_raw)} property cards")

    # Loop through all the properties on the page
    property_count = 0
    for property_raw in properties_raw:
        try:
            # Extract the details from the tags
            property_details = ext.details_extractor(property_raw)
            # Add the details to the DataFrame
            properties_df.loc[property_count, :] = property_details
            property_count += 1
        except Exception as e:
            print(f"⚠️ Error extracting property {property_count + 1}: {e}")
            continue
        
    print(f"✅ Successfully extracted {property_count} properties")
    return properties_df

