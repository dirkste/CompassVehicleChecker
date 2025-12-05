"""
VehicleStatusChecker - Main automation script for validating vehicle statuses.

This script:
1. Reads MVA numbers from mvas.csv
2. Logs in to Compass application
3. Searches for each MVA
4. Validates Lighthouse status and open items
5. Logs PASS/FAIL results with specific failure reasons
"""

import csv
import logging
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.keys import Keys

from login_page import LoginPage
from mva_input_page import MVAInputPage
from VehicleDashboardPage import VehicleDashboardPage


class CustomFormatter(logging.Formatter):
    """Custom formatter to match the strict MM/DD/YYYY HH:MM: [LEVEL] Message format."""
    
    def format(self, record):
        # Get current time in MM/DD/YYYY HH:MM format
        timestamp = datetime.now().strftime("%m/%d/%Y %H:%M")
        
        # Format: MM/DD/YYYY HH:MM: [LEVEL] Message
        log_message = f"{timestamp}: [{record.levelname}] {record.getMessage()}"
        
        return log_message


def setup_logging():
    """Configure logging with strict date/time format."""
    # Create logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(CustomFormatter())
    logger.addHandler(console_handler)
    
    # File handler (optional - logs to file as well)
    file_handler = logging.FileHandler('vehicle_status_checker.log', mode='a')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(CustomFormatter())
    logger.addHandler(file_handler)
    
    return logger


def print_session_header():
    """Print a distinct border header to separate sessions."""
    border = "=" * 80
    timestamp = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
    
    print("\n" + border)
    print(f"{'VEHICLE STATUS CHECKER - NEW SESSION':^80}")
    print(f"{timestamp:^80}")
    print(border + "\n")


def read_mvas_from_csv(csv_path='mvas.csv'):
    """
    Read MVA numbers from CSV file.
    
    Args:
        csv_path: Path to the CSV file (default: mvas.csv)
        
    Returns:
        list: List of MVA numbers
    """
    mvas = []
    try:
        with open(csv_path, 'r', newline='') as csvfile:
            reader = csv.reader(csvfile)
            for row in reader:
                if row and row[0].strip():  # Skip empty rows
                    mvas.append(row[0].strip())
        
        logging.info(f"Loaded {len(mvas)} MVAs from {csv_path}")
        return mvas
        
    except FileNotFoundError:
        logging.error(f"CSV file not found: {csv_path}")
        return []
    except Exception as e:
        logging.error(f"Error reading CSV file: {e}")
        return []


def search_mva(driver, mva_input_page, mva):
    """
    Search for an MVA in the Compass application.
    
    Args:
        driver: WebDriver instance
        mva_input_page: MVAInputPage instance
        mva: MVA number to search
        
    Returns:
        bool: True if search was successful, False otherwise
    """
    try:
        # Find the MVA input field
        input_field = mva_input_page.find_input()
        
        if not input_field:
            logging.error(f"Could not find MVA input field for {mva}")
            return False
        
        # Clear any existing text
        input_field.clear()
        time.sleep(0.5)
        
        # Enter the MVA
        input_field.send_keys(mva)
        logging.info(f"Entered MVA: {mva}")
        
        # Press Enter to search
        input_field.send_keys(Keys.RETURN)
        logging.info(f"Submitted search for MVA: {mva}")
        
        # Wait for UI to populate (as specified: ~5 seconds)
        logging.info("Waiting 5 seconds for UI to populate...")
        time.sleep(5)
        
        return True
        
    except Exception as e:
        logging.error(f"Error searching for MVA {mva}: {e}")
        return False


def clear_search(driver, mva_input_page):
    """
    Clear the search field to prepare for the next MVA.
    
    Args:
        driver: WebDriver instance
        mva_input_page: MVAInputPage instance
    """
    try:
        input_field = mva_input_page.find_input()
        if input_field:
            input_field.clear()
            logging.info("Cleared search field for next MVA")
    except Exception as e:
        logging.warning(f"Error clearing search field: {e}")


def main():
    """Main execution function."""
    # Print session header
    print_session_header()
    
    # Setup logging
    logger = setup_logging()
    
    logging.info("Starting Vehicle Status Checker")
    
    # Read MVAs from CSV
    mvas = read_mvas_from_csv('mvas.csv')
    
    if not mvas:
        logging.error("No MVAs to process. Exiting.")
        return
    
    logging.info(f"Processing {len(mvas)} MVAs")
    
    # Initialize WebDriver (Chrome example - adjust as needed)
    driver = None
    
    try:
        # Setup Chrome driver
        options = webdriver.ChromeOptions()
        # Uncomment the next line to run headless
        # options.add_argument('--headless')
        driver = webdriver.Chrome(options=options)
        driver.maximize_window()
        
        logging.info("WebDriver initialized successfully")
        
        # Initialize page objects
        login_page = LoginPage(driver)
        mva_input_page = MVAInputPage(driver)
        dashboard_page = VehicleDashboardPage(driver)
        
        # TODO: Replace with actual credentials
        # These should be loaded from environment variables or config file
        USERNAME = "your.email@company.com"
        PASSWORD = "your_password"
        WWID = "your_wwid"
        
        logging.info("Performing login...")
        login_result = login_page.ensure_ready(USERNAME, PASSWORD, WWID)
        
        if login_result.get("status") != "ok":
            logging.error(f"Login failed: {login_result.get('reason', 'Unknown')}")
            return
        
        logging.info("Login successful - ready to process MVAs")
        
        # Process each MVA
        results = []
        for idx, mva in enumerate(mvas, 1):
            logging.info(f"Processing MVA {idx}/{len(mvas)}: {mva}")
            
            # Search for the MVA
            if not search_mva(driver, mva_input_page, mva):
                logging.error(f"Failed to search for MVA {mva} - skipping")
                results.append({
                    "mva": mva,
                    "passed": False,
                    "failure_reasons": ["Failed to search"]
                })
                continue
            
            # Validate the vehicle
            validation_result = dashboard_page.validate_vehicle(mva)
            results.append(validation_result)
            
            # Log the result
            if validation_result["passed"]:
                logging.info(f"MVA {mva}: PASS")
            else:
                failure_details = "; ".join(validation_result["failure_reasons"])
                logging.error(f"MVA {mva}: FAIL - {failure_details}")
            
            # Clear search for next iteration (except on last MVA)
            if idx < len(mvas):
                clear_search(driver, mva_input_page)
                time.sleep(1)  # Brief pause between searches
        
        # Summary
        logging.info("=" * 80)
        logging.info("VALIDATION SUMMARY")
        logging.info("=" * 80)
        
        passed_count = sum(1 for r in results if r["passed"])
        failed_count = len(results) - passed_count
        
        logging.info(f"Total MVAs processed: {len(results)}")
        logging.info(f"Passed: {passed_count}")
        logging.info(f"Failed: {failed_count}")
        
        # List failed MVAs with reasons
        if failed_count > 0:
            logging.info("\nFailed MVAs:")
            for result in results:
                if not result["passed"]:
                    reasons = "; ".join(result["failure_reasons"])
                    logging.info(f"  - {result['mva']}: {reasons}")
        
        logging.info("Vehicle Status Checker completed")
        
    except Exception as e:
        logging.error(f"Fatal error in main execution: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        if driver:
            logging.info("Closing WebDriver")
            driver.quit()


if __name__ == "__main__":
    main()
