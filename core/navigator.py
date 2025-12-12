"""
Navigator utility for page navigation.

Provides navigation functionality with logging.
"""

from utils.logger import app_log


class Navigator:
    """Handles page navigation."""
    
    def __init__(self, driver):
        self.driver = driver
    
    def go_to(self, url, label=None):
        """
        Navigate to a URL.
        
        Args:
            url: URL to navigate to
            label: Optional label for logging
        """
        if label:
            app_log.info(f"Navigating to {label}: {url}")
        else:
            app_log.info(f"Navigating to {url}")
        
        self.driver.get(url)
