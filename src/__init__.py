# This file makes the src directory a Python package
# Define the __all__ variable
__all__ = ["extractors", "crawler", "scraper"]

# Import the submodules
from . import extractors
from . import crawler
from . import scraper