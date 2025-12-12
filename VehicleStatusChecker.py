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

from utils.logger import app_log, audit_log
from pages.login_page import LoginPage
from pages.mva_input_page import MVAInputPage
from pages.VehicleDashboardPage import VehicleDashboardPage


class AuditFormatter(logging.Formatter):
    """Custom formatter for data audit log: {date}{time}: {Data Check} {Result}"""
    def format(self, record):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"{timestamp}: {record.getMessage()}"


class AppFormatter(logging.Formatter):
    """Standard formatter for application log."""
    def format(self, record):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"{timestamp} [{record.levelname}] {record.name}: {record.getMessage()}"


def setup_logging():
    """Configure separate loggers for application and audit."""
    # 1. Configure Application Logger (Technical)
    app_log.setLevel(logging.INFO)
    app_log.propagate = False  # Don't propagate to root
    
    # App File Handler
    app_handler = logging.FileHandler('application.log', mode='a')
    app_handler.setFormatter(AppFormatter())
    app_log.addHandler(app_handler)
    
    # App Console Handler (Optional: also print technical logs to console)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(AppFormatter())
    app_log.addHandler(console_handler)

    # 2. Configure Audit Logger (Data)
    audit_log.setLevel(logging.INFO)
    audit_log.propagate = False
    
    # Audit File Handler
    audit_handler = logging.FileHandler('data_audit.log', mode='a')
    audit_handler.setFormatter(AuditFormatter())
    audit_log.addHandler(audit_handler)
    
    # Audit Console Handler (Print data results to console too)
    audit_console = logging.StreamHandler()
    audit_console.setFormatter(AuditFormatter())
    audit_log.addHandler(audit_console)
    
    # Silence external libraries in app log
    logging.getLogger("selenium").setLevel(logging.ERROR)
    logging.getLogger("urllib3").setLevel(logging.ERROR)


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
        
        # Wait for UI to populate (increased wait time for slow loading)
        logging.info("Waiting 15 seconds for UI to populate...")
        time.sleep(15)
        
        # Debug: Save page source to see what's actually displayed
        try:
            with open(f"page_source_{mva}.html", "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            logging.info(f"Saved page source to page_source_{mva}.html for debugging")
        except Exception as e:
            logging.warning(f"Could not save page source: {e}")
        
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
    setup_logging()
    
    app_log.info("Starting Vehicle Status Checker")
    
    # Read MVAs from CSV
    mvas = read_mvas_from_csv('mvas_test.csv')
    
    if not mvas:
        app_log.error("No MVAs to process. Exiting.")
        return
    
    app_log.info(f"Processing {len(mvas)} MVAs")
    
    # Initialize WebDriver (Chrome example - adjust as needed)
    driver = None
    
    try:
        # Setup Chrome driver
        options = webdriver.ChromeOptions()
        options.add_argument("--incognito")  # Equivalent to --inprivate
        options.add_argument("--start-maximized")
        # Suppress browser logging (DevTools listening, etc.)
        options.add_experimental_option('excludeSwitches', ['enable-logging'])
        # Suppress geolocation prompts
        options.add_experimental_option("prefs", {
            "profile.default_content_setting_values.geolocation": 2
        })
        
        # Uncomment the next line to run headless
        # options.add_argument('--headless')
        
        driver = webdriver.Chrome(options=options)
        # driver.maximize_window() # Handled by options
        
        app_log.info("Chrome WebDriver initialized successfully")
        
        # Initialize page objects
        login_page = LoginPage(driver)
        mva_input_page = MVAInputPage(driver)
        dashboard_page = VehicleDashboardPage(driver)
        
        # Credentials for E2E testing
        USERNAME = "xe96693@co.abg.com"
        PASSWORD = "Eds12345!"
        WWID = "e96693"
        
        app_log.info("Performing login...")
        login_result = login_page.ensure_ready(USERNAME, PASSWORD, WWID)
        
        if login_result.get("status") != "ok":
            app_log.error(f"Login failed: {login_result.get('reason', 'Unknown')}")
            return
        
        app_log.info("Login successful - ready to process MVAs")
        
        # Process each MVA
        results = []
        for idx, mva in enumerate(mvas, 1):
            app_log.info(f"Processing MVA {idx}/{len(mvas)}: {mva}")
            
            # Search for the MVA
            if not search_mva(driver, mva_input_page, mva):
                app_log.error(f"Failed to search for MVA {mva} - skipping")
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
                audit_log.info(f"MVA {mva}: PASS\n")
            else:
                failure_details = "; ".join(validation_result["failure_reasons"])
                audit_log.info(f"MVA {mva}: FAIL - {failure_details}\n")
            
            # Clear search for next iteration (except on last MVA)
            if idx < len(mvas):
                clear_search(driver, mva_input_page)
                time.sleep(1)  # Brief pause between searches
        
        app_log.info("Vehicle Status Checker completed")
        
    except Exception as e:
        app_log.error(f"Fatal error in main execution: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        if driver:
            app_log.info("Closing WebDriver")
            driver.quit()


if __name__ == "__main__":
    main()
