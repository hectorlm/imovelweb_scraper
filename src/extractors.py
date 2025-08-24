import re


def find_substring(substring, string):
    """
    Find a substring inside a string and return it.
    If there is no match, return 0.

    Args:
        substring (str): Substring to find (supports regex)
        string (str): String to search

    Returns:
        match (str): The first occurence of the substring inside the string,
                     or 0 if there is no match
    """
    
    try:
        match = re.findall(substring, string)[0]
    except IndexError:
        match = '0'

    return match


def details_extractor(property_raw):
    # Get the text of the tag containing the price of the property
    price_raw = property_raw.find("div", {"class": "postingPrices-module__price"}).get_text()
    # Extract the price from the text and convert it to a float
    price = float(find_substring("[0-9.]+", price_raw).replace(".", ""))
    # print(f"💰 Extracted price: {price}")

    try:
        # Try to get the text of the tag containing the condo fee
        condo_fee_raw = property_raw.find("div", {"class": "postingPrices-module__expenses postingPrices-module__expenses-property-listing"}).get_text()
        # Try to extract the condo fee from the text and convert it to a float
        condo_fee = float(find_substring("[0-9.]+", condo_fee_raw).replace(".", ""))
    except AttributeError:
        # Some properties don't have a condo fee, so in these cases define its value as 0
        condo_fee = 0
    # print(f"🏢 Extracted condo fee: {condo_fee}")

    # Get the text of the tag containing the district of the property
    district_raw = property_raw.find("h2", {"class": "postingLocations-module__location-text"}).get_text()
    # Split the text on the commas to separete the district from the city
    district_raw = [x.strip("\n ") for x in district_raw.split(",")]
    # Define the district and city
    district = district_raw[0]
    city = district_raw[1]
    # print(f"🏙️ Extracted district: {district}, city: {city}")

    # Get the text of the tag containing the address of the property
    address_raw = property_raw.find("div", {"class": "postingLocations-module__location-address postingLocations-module__location-address-in-listing"}).get_text()
    address = address_raw.strip("\n ")
    # print(f"📍 Extracted address: {address}")
    # Get the text of the tag containing the details of the property
    details_raw = property_raw.find("h3", {"class": "postingMainFeatures-module__posting-main-features-block postingMainFeatures-module__posting-main-features-block-one-line"})
    details = details_raw.get_text().replace("\n", "").replace("\t", "")
    # print(f"ℹ️ Extracted details: {details}")
    # Extract the details from the text
    total_area = int(find_substring("(\d+) m²", details))
    # print(f"📏 Extracted total area: {total_area} m²")
    bedrooms = int(find_substring("(\d+) quarto", details))
    # print(f"🛏️ Extracted bedrooms: {bedrooms}")
    bathrooms = int(find_substring("(\d+) ban", details))
    # print(f"🚽 Extracted bathrooms: {bathrooms}")
    garage_spots = int(find_substring("(\d+) vaga", details))
    # print(f"🚗 Extracted garage spots: {garage_spots}")
    
    # Get the link to the listing
    link = property_raw.find("a")["href"]
    # print(f"🔗 Extracted link: {link}")

    # Get details from the listing
    description = property_raw.find("h3", {"class": "postingCard-module__posting-description"}).get_text()
    # print(f"📄 Extracted description: {description}")

    return [link, price, condo_fee, district,
            city, address, total_area, bedrooms, bathrooms,
            garage_spots, description]