from collections import OrderedDict
import math
import pandas as pd
import random
import re
import sys
import time
from tqdm import tqdm
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

# Add current directory to path for local imports
sys.path.append(".")
sys.path.append("src")

try:
    import scraper as scrp
except ImportError as e:
    print(f"Error importing scraper module: {e}")
    sys.exit(1)


# Configuration constants
DEFAULT_TIMEOUT = 60000
PAGE_LOAD_WAIT = 15000
SCROLL_DELAY_MIN = 15.0  # Increased minimum delay
SCROLL_DELAY_MAX = 45.0  # Increased maximum delay
MAX_PAGES_LIMIT = 1000
DEFAULT_PROPERTIES_PER_PAGE = 30
HEADLESS_BROWSING = True

# Retry configuration
MAX_RETRIES = 5
RETRY_DELAY_MIN = 10.0  # Increased minimum delay between retries
RETRY_DELAY_MAX = 30.0  # Increased maximum delay between retries
BACKOFF_MULTIPLIER = 2  # Exponential backoff multiplier

# Anti-detection configuration
SESSION_RESET_INTERVAL = 5  # Reset browser session every N pages
HUMAN_BEHAVIOR_DELAY = True  # Enable human-like behavior simulation
MAX_CONSECUTIVE_PAGES = 8  # Maximum pages before forced break

# User agent rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/115.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
]

# Proxy configuration (consider rotating if you have multiple)
PROXY_CONFIG = {"server": "200.174.198.86:8888"}


def crawler(property_type, filename):
    """
    Crawl through all the Curitiba-PR pages, scrape the information from each property and save it.

    Args:
        property_type (str): Type of property (casas or apartamentos)
        filename (str): Filename to use when saving the data
        
    Raises:
        ValueError: If property_type is not valid
        FileNotFoundError: If data directory cannot be created
    """
    
    # Validate input
    if property_type not in ['casas', 'apartamentos']:
        raise ValueError(f"Invalid property type: {property_type}. Must be 'casas' or 'apartamentos'")
    
    # Create data directory if it doesn't exist
    import os
    os.makedirs("data", exist_ok=True)
    os.makedirs("htmls", exist_ok=True)
            
    # Scrape all pages
    _scrape_all_pages(property_type, filename, 1)
            
    # Post-process: remove duplicates
    _remove_duplicates(filename)
    return 0



def _scrape_all_pages(property_type, filename, total_pages):
    """
    Scrape all pages of property listings with enhanced anti-detection.
    
    Args:
        property_type (str): Type of property (casas or apartamentos)
        filename (str): Output filename
        total_pages (int): Total number of pages to scrape (defaults to 1 if not calculated)
    """
    # Scrape first page with retry
    page_number = 1
    page_link = f"https://www.imovelweb.com.br/{property_type}-venda-curitiba-pr-pagina-{page_number}.html"
    
    print(f"🚀 Starting to scrape first page: {page_link}")
    content = _navigate_to_page_with_retry(page_link)
    
    if not content:
        print(f"💀 Aborting: Failed to load initial page after all retries")
        raise Exception(f"Failed to load initial page {page_link} after {MAX_RETRIES + 1} attempts")

    # Save first page
    with open(f"htmls/page_1.html", "w", encoding='utf-8') as text_file:
        text_file.write(content)
    print(f"💾 Saved page 1 HTML")

    # Get total number of pages from the first page content
    if total_pages == 1:  # If not calculated yet, calculate from first page
        total_pages = get_number_pages(content)
        print(f"📊 Total pages to scrape: {total_pages}")
    
    # Limit pages to avoid detection (scrape in batches if needed)
    pages_to_scrape = min(total_pages, MAX_CONSECUTIVE_PAGES)
    successful_pages = 1  # We already got page 1
    failed_pages = []
    
    print(f"🎯 Target for this session: {pages_to_scrape} pages (out of {total_pages} total)")
    print(f"⚠️  Bot detection avoidance: Limiting to {MAX_CONSECUTIVE_PAGES} pages per session")
    
    for page_number in tqdm(range(2, pages_to_scrape + 1), desc="Scraping Pages", unit="page"):
        page_link = f"https://www.imovelweb.com.br/{property_type}-venda-curitiba-pr-pagina-{page_number}.html"
        
        print(f"\n🔄 Processing page {page_number}/{pages_to_scrape}")
        
        # Implement session reset every N pages
        if (page_number - 1) % SESSION_RESET_INTERVAL == 0 and page_number > 1:
            print(f"🔄 Session reset interval reached - taking extended break...")
            extended_break = 60 + random.random() * 120  # 1-3 minute break
            print(f"⏳ Extended break: {extended_break:.1f} seconds")
            time.sleep(extended_break)
        
        # Human-like behavior simulation
        if HUMAN_BEHAVIOR_DELAY and page_number > 1:
            _simulate_human_behavior()
        
        # Try to navigate to the page with retry
        content = _navigate_to_page_with_retry(page_link)
        
        if not content:
            print(f"❌ Failed to load page {page_number} after all retries")
            failed_pages.append(page_number)
            continue
        
        try:
            # Save HTML content
            with open(f"htmls/page_{page_number}.html", "w", encoding='utf-8') as text_file:
                text_file.write(content)
            
            print(f"✅ Successfully saved page {page_number}")
            successful_pages += 1
            
            # Scrape the data of all the properties on the page
            properties_df = scrp.page_scraper(content)
            
            # Save data to CSV
            _save_to_csv(properties_df, filename, page_number == 1)
            
        except Exception as e:
            print(f"💥 Error processing page {page_number}: {e}")
            failed_pages.append(page_number)
            continue

        # Enhanced random delay to avoid being blocked
        delay = SCROLL_DELAY_MIN + (SCROLL_DELAY_MAX - SCROLL_DELAY_MIN) * random.random()
        print(f"⏳ Waiting {delay:.1f}s before next page...")
        time.sleep(delay)
    
    # Summary
    print(f"\n📈 Scraping Summary:")
    print(f"✅ Successfully scraped: {successful_pages}/{pages_to_scrape} pages")
    if failed_pages:
        print(f"❌ Failed pages: {failed_pages}")
    else:
        print(f"🎉 All pages scraped successfully!")
    
    if pages_to_scrape < total_pages:
        remaining_pages = total_pages - pages_to_scrape
        print(f"\n⚠️  {remaining_pages} pages remaining. Consider running again later to continue scraping.")
        print(f"💡 Tip: Start from page {pages_to_scrape + 1} in next session to avoid re-detection.")



def _navigate_to_page_with_retry(page_link, max_retries=MAX_RETRIES):
    """
    Navigate to a page with retry logic for handling network errors.
    
    Args:
        page_link (str): URL to navigate to
        max_retries (int): Maximum number of retry attempts
        
    Returns:
        str: Page content or None if all retries failed
    """
    retry_count = 0
    
    while retry_count <= max_retries:
        try:
            content = _navigate_to_page(page_link)
            if content:
                if retry_count > 0:
                    print(f"✅ Successfully loaded {page_link} after {retry_count} retries")
                return content
            else:
                print(f"❌ No content returned for {page_link}")
                
        except Exception as e:
            error_msg = str(e)
            print(f"❌ Attempt {retry_count + 1}/{max_retries + 1} failed for {page_link}: {error_msg}")
            
            # Check if it's a retryable error
            retryable_errors = [
                "net::ERR_CONNECTION_RESET",
                "net::ERR_TIMED_OUT", 
                "net::ERR_CONNECTION_REFUSED",
                "net::ERR_NAME_NOT_RESOLVED",
                "net::ERR_EMPTY_RESPONSE",
                "Timeout",
                "timeout",
                "Connection",
                "connection"
            ]
            
            is_retryable = any(err_type in error_msg for err_type in retryable_errors)
            
            if not is_retryable:
                print(f"🚫 Non-retryable error for {page_link}: {error_msg}")
                return None
        
        if retry_count < max_retries:
            # Calculate delay with exponential backoff
            base_delay = RETRY_DELAY_MIN + (RETRY_DELAY_MAX - RETRY_DELAY_MIN) * random.random()
            delay = base_delay * (BACKOFF_MULTIPLIER ** retry_count)
            
            print(f"⏳ Waiting {delay:.1f} seconds before retry {retry_count + 1}...")
            time.sleep(delay)
            
        retry_count += 1
    
    print(f"💀 All {max_retries + 1} attempts failed for {page_link}")
    return None


def _navigate_to_page(page_link):
    """
    Navigate to a page and return its content.
    Creates a fresh browser instance for each request to avoid detection.
    
    Args:
        page_link (str): URL to navigate to
        
    Returns:
        str: Page content or None if navigation failed
        
    Raises:
        Exception: For any navigation errors (caught by retry mechanism)
    """
    with sync_playwright() as playwright:
        browser = None
        context = None
        page = None
        
        try:
            browser = playwright.chromium.launch(
                headless=HEADLESS_BROWSING, 
                proxy=get_proxy(),
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-extensions',
                    '--no-first-run',
                    '--disable-default-apps',
                    '--disable-features=VizDisplayCompositor',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding',
                    '--disable-field-trial-config',
                    '--disable-ipc-flooding-protection'
                ]
            )

            context = browser.new_context(
                user_agent=get_user_agent(),
                viewport={'width': 1920, 'height': 1080},
                locale='pt-BR',
                timezone_id='America/Sao_Paulo',
                extra_http_headers={
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                }
            )
            add_init_script(context)
            
            page = context.new_page()
            print(f"🌐 Attempting to navigate to: {page_link}")
            
            # Simulate human-like behavior before navigation
            time.sleep(1 + random.random() * 2)  # 1-3 second delay
            
            # Navigate with timeout
            response = page.goto(page_link, timeout=DEFAULT_TIMEOUT, wait_until='domcontentloaded')
            
            # Check response status
            if response and response.status >= 400:
                raise Exception(f"HTTP {response.status} error for {page_link}")
            
            # Check for Cloudflare challenge immediately
            initial_content = page.content()
            if 'challenges.cloudflare.com' in initial_content or 'Desbloqueie' in initial_content:
                print(f"🛡️  Cloudflare challenge detected, waiting for resolution...")
                page.wait_for_timeout(20000)  # Wait 20 seconds for challenge
                
                # Check again after waiting
                content_after_wait = page.content()
                if 'challenges.cloudflare.com' in content_after_wait or 'Desbloqueie' in content_after_wait:
                    raise Exception("Cloudflare challenge not resolved - page blocked")
                else:
                    print(f"✅ Cloudflare challenge resolved successfully")
            
            # Simulate human reading time
            page.wait_for_timeout(PAGE_LOAD_WAIT)
            
            # Simulate scrolling behavior (anti-detection)
            _simulate_scrolling(page)
            
            # Add random delay to appear more human-like
            delay = SCROLL_DELAY_MIN + (SCROLL_DELAY_MAX - SCROLL_DELAY_MIN) * random.random()
            time.sleep(delay)
            
            content = page.content()
            
            if not content or len(content) < 1000:  # Sanity check for content length
                raise Exception(f"Received suspiciously short content ({len(content) if content else 0} chars)")
            
            # Check for bot detection indicators
            if _check_bot_detection(content):
                raise Exception("Bot detection triggered - page blocked")
            
            return content
            
        except Exception as e:
            # Re-raise the exception to be caught by retry mechanism
            raise Exception(f"Navigation failed: {str(e)}")
            
        finally:
            # Ensure cleanup happens
            try:
                if context:
                    context.close()
                if browser:
                    browser.close()
            except Exception as cleanup_error:
                print(f"⚠️ Warning: Cleanup error: {cleanup_error}")



def _save_to_csv(properties_df, filename, include_header=True):
    """
    Save DataFrame to CSV file.
    
    Args:
        properties_df: pandas DataFrame with property data
        filename (str): Output filename
        include_header (bool): Whether to include column headers
    """
    try:
        mode = "w" if include_header else "a"
        properties_df.to_csv(
            path_or_buf=f"data/{filename}.csv",
            mode=mode,
            header=include_header,
            index=False,
            encoding='utf-8'  # Handle Unicode characters
        )
    except Exception as e:
        print(f"Error saving data to CSV: {e}")



def _remove_duplicates(filename):
    """
    Remove duplicate entries from the saved CSV file.
    
    Args:
        filename (str): CSV filename to process
    """
    try:
        csv_path = f"data/{filename}.csv"
        if not pd.io.common.file_exists(csv_path):
            print(f"CSV file {csv_path} not found. Skipping duplicate removal.")
            return
            
        database = pd.read_csv(csv_path, encoding='utf-8')
        original_count = len(database)
        
        database = database.drop_duplicates("link")
        final_count = len(database)
        
        database.to_csv(csv_path, index=False, encoding='utf-8')
        print(f"Removed {original_count - final_count} duplicate entries. Final count: {final_count}")
        
    except Exception as e:
        print(f"Error removing duplicates: {e}")
    
    
    
def get_number_pages(page_content):
    """
    Scrape information from a imovelweb search page and return the total number 
    of pages for the search.
    
    Args:
        page_content (str): HTML content of the page

    Returns:
        int: Total number of pages (minimum 1, maximum MAX_PAGES_LIMIT)
    """
    if not page_content:
        print("Warning: Empty page content provided")
        return 1
    
    try:
        soup = BeautifulSoup(page_content, "html.parser")

        title_selector = "h1.postingsTitle-module__title"

        total_listings_raw = soup.select_one(title_selector)
        
        if not total_listings_raw:
            print("Warning: Could not find total listings element")
            return 1
        
        total_listings_text = total_listings_raw.get_text()
        
        # Extract the number of properties from the tag
        numbers = re.findall(r"[0-9.]+", total_listings_text)
        if not numbers:
            print("Warning: Could not extract number from listings text")
            return 1
            
        total_listings = int(numbers[0].replace(".", ""))
        
        # Try to get actual properties per page from the current page
        property_selector = "div.postingsList-module__card-container"
        
        properties_per_page = 0
        properties_per_page = len(soup.select(property_selector))

        if properties_per_page == 0:
            print("Warning: No properties found on page, using default")
            properties_per_page = DEFAULT_PROPERTIES_PER_PAGE
        
        # Calculate total pages
        total_pages = math.ceil(total_listings / properties_per_page)
        
        # Apply limits
        total_pages = max(1, min(total_pages, MAX_PAGES_LIMIT))
        
        print(f"Found {total_listings} total listings, {properties_per_page} per page")
        return total_pages
        
    except Exception as e:
        print(f"Error calculating number of pages: {e}")
        return 1


def get_user_agent():
    """Get a random user agent string for browser requests."""
    import random
    return random.choice(USER_AGENTS)


def get_proxy():
    """Get proxy configuration."""
    return PROXY_CONFIG


def add_init_script(context):
    """
    Add enhanced anti-detection scripts to the browser context.
    
    Args:
        context: Playwright browser context
    """
    try:
        context.add_init_script("""
            // Remove webdriver property
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            
            // Override the plugins property to use a custom getter
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Override the languages property to use a custom getter
            Object.defineProperty(navigator, 'languages', {
                get: () => ['pt-BR', 'pt', 'en']
            });
            
            // Override the chrome property to avoid detection
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
            
            // Remove webdriver from window
            delete window.webdriver;
            
            // Override permission API
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            
            // Fake WebGL vendor and renderer
            const getParameter = WebGLRenderingContext.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) {
                    return 'Intel Inc.';
                }
                if (parameter === 37446) {
                    return 'Intel Iris OpenGL Engine';
                }
                return getParameter(parameter);
            };
            
            // Enhanced Cloudflare bypass techniques
            Object.defineProperty(navigator, 'platform', {
                get: function() { return 'Win32'; }
            });
            
            Object.defineProperty(navigator, 'hardwareConcurrency', {
                get: function() { return 4; }
            });
            
            // Override screen properties
            Object.defineProperty(screen, 'colorDepth', {
                get: function() { return 24; }
            });
            
            // Remove automation indicators
            Object.defineProperty(navigator, 'maxTouchPoints', {
                get: function() { return 0; }
            });
            
            // Mock battery API to appear more human
            Object.defineProperty(navigator, 'getBattery', {
                get: function() { 
                    return function() {
                        return Promise.resolve({
                            level: 0.8,
                            charging: true,
                            chargingTime: 3600,
                            dischargingTime: Infinity
                        });
                    };
                }
            });
        """)
    except Exception as e:
        print(f"Warning: Failed to add anti-detection script: {e}")


def _simulate_human_behavior():
    """Simulate human-like pauses between page requests."""
    # Random thinking/reading time
    thinking_time = 5 + random.random() * 10  # 5-15 seconds
    print(f"🤔 Simulating human thinking time: {thinking_time:.1f}s")
    time.sleep(thinking_time)


def _simulate_scrolling(page):
    """Simulate human-like scrolling behavior on the page."""
    try:
        # Random number of scroll actions
        scroll_actions = random.randint(2, 5)
        
        for i in range(scroll_actions):
            # Random scroll distance
            scroll_y = random.randint(300, 800)
            
            # Scroll down
            page.evaluate(f"window.scrollBy(0, {scroll_y})")
            time.sleep(0.5 + random.random())  # Random pause between scrolls
            
        # Scroll back to top
        page.evaluate("window.scrollTo(0, 0)")
        time.sleep(1)
        
    except Exception as e:
        print(f"⚠️ Warning: Scrolling simulation failed: {e}")


def _check_bot_detection(content):
    """
    Check if the page content indicates bot detection.
    
    Args:
        content (str): HTML content to check
        
    Returns:
        bool: True if bot detection is suspected
    """
    if not content:
        return True
        
    bot_indicators = [
        'blocked',
        'captcha',
        'robot',
        'automation',
        'suspicious activity',
        'access denied',
        'forbidden',
        'too many requests',
        'rate limit',
        'cloudflare',
        'challenges.cloudflare.com',
        'desbloqueie',
        'please complete the security check',
        'checking your browser',
        'verificando seu navegador'
    ]
    
    content_lower = content.lower()
    for indicator in bot_indicators:
        if indicator in content_lower:
            print(f"🚫 Bot detection indicator found: '{indicator}'")
            return True
    
    # Check for suspiciously short content
    if len(content) < 5000:  # Most property pages are much longer
        print(f"🚫 Suspiciously short content: {len(content)} characters")
        return True
        
    return False


# Main execution
if __name__ == "__main__":
    # Example usage
    print("This module should be imported, not run directly.")
    print("Use: from crawler import crawler")
    print("Then: crawler('apartamentos', 'my_data_file')")