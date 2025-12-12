"""
VehicleDashboardPage - Page Object for validating vehicle status in Compass.

This module contains methods to validate:
1. Lighthouse status (must be "Rentable")
2. Open complaints (must have none)
3. Open workitems (must have none)
"""

import time
import logging
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, TimeoutException, StaleElementReferenceException

from utils.logger import app_log, audit_log
from utils.ui_helpers import find_element, safe_wait


class VehicleDashboardPage:
    """Page object for vehicle dashboard validation."""

    def __init__(self, driver):
        self.driver = driver

    def _click_tab(self, tab_name_partial):
        """
        Helper to find and click a tab by partial text.
        """
        try:
            # XPath to find a tab with partial text (case-insensitive usually handled by normalize-space or translate if needed)
            # Here assuming standard capitalization in UI
            xpath = f"//div[contains(@class, 'tab-label') and contains(text(), '{tab_name_partial}')]"
            
            tab = self.driver.find_element(By.XPATH, xpath)
            tab.click()
            app_log.info(f"  -> Clicked tab: '{tab_name_partial}'")
            time.sleep(1) # Wait for tab content
            return True
        except Exception as e:
            app_log.debug(f"  -> Tab '{tab_name_partial}' not found or not clickable: {e}")
            return False

    def check_lighthouse_status(self):
        """
        Validate that the Lighthouse field shows 'Rentable'.
        
        Returns:
            dict: {"valid": bool, "actual_value": str or None, "error": str or None}
        """
        try:
            # Try multiple XPath strategies to find the Lighthouse field
            # Note: Classes have dynamic suffixes like __1ad7kyc
            lighthouse_xpaths = [
                # Strategy 1: Use starts-with for class names (handles dynamic suffixes)
                (
                    "//div[starts-with(@class, 'vehicle-property-name') and text()='Lighthouse']"
                    "/following-sibling::div[starts-with(@class, 'vehicle-property-value')]"
                ),
                # Strategy 2: Fallback to text content if classes change
                "//div[text()='Lighthouse']/following-sibling::div"
            ]
            
            element = None
            for xpath in lighthouse_xpaths:
                try:
                    element = self.driver.find_element(By.XPATH, xpath)
                    if element:
                        break
                except NoSuchElementException:
                    continue
            
            # Retry logic for finding the element (it might be slow to load)
            max_retries = 5
            for attempt in range(max_retries):
                if element:
                    break
                time.sleep(2)
                for xpath in lighthouse_xpaths:
                    try:
                        element = self.driver.find_element(By.XPATH, xpath)
                        if element:
                            break
                    except NoSuchElementException:
                        continue
                if not element and attempt < max_retries - 1:
                     app_log.debug(f"Lighthouse field not found, retrying... ({attempt+1}/{max_retries})")

            if not element:
                return {"valid": False, "actual_value": None, "error": "Field not found"}
            
            actual_value = element.text.strip()
            is_valid = actual_value == "Rentable"
            
            return {
                "valid": is_valid,
                "actual_value": actual_value,
                "error": None if is_valid else f"Expected 'Rentable', got '{actual_value}'"
            }
            
        except Exception as e:
            app_log.error(f"Error checking Lighthouse status: {e}")
            return {"valid": False, "actual_value": None, "error": f"Exception: {str(e)}"}

    def check_open_complaints(self):
        """
        Check for open complaints.
        Must be 0 open complaints.
        """
        # Ensure we are on the Complaints tab
        self._click_tab("Complaints")
        
        try:
            # Find all complaint records
            # XPath: Look for the container of complaint cards
            complaint_cards = self.driver.find_elements(By.XPATH, "//div[contains(@class, 'complaint-record')]")
            
            open_complaints = []
            for card in complaint_cards:
                # Check status of each card
                try:
                    # Status is usually in a child div with specific class or text
                    # Adjust XPath based on actual DOM structure
                    status_element = card.find_element(By.XPATH, ".//div[starts-with(@class, 'status-badge')]")
                    status = status_element.text.strip()
                    
                    # Only 'Open' status is considered an open complaint
                    if status.lower() == 'open':
                        open_complaints.append(status)
                except NoSuchElementException:
                    # If no status element, assume it's open or investigate
                    # For now, log warning and treat as potential issue if strict
                    # But if we can't find status, maybe it's not a complaint card?
                    # Let's assume valid card has status.
                    
                    # Retry for stale element
                    retries = 3
                    found = False
                    for _ in range(retries):
                        try:
                            status_element = card.find_element(By.XPATH, ".//div[starts-with(@class, 'status-badge')]")
                            status = status_element.text.strip()
                            if status.lower() == 'open':
                                open_complaints.append(status)
                            found = True
                            break
                        except (NoSuchElementException, StaleElementReferenceException):
                            time.sleep(1)
                    
                    if not found:
                        app_log.debug("Stale element or no status on complaint card, skipping")

            open_count = len(open_complaints)
            is_valid = open_count == 0
            
            if not is_valid:
                app_log.debug(f"[VALIDATION] Found {open_count} open complaint(s)")
            
            return {
                "valid": is_valid,
                "open_count": open_count,
                "error": None if is_valid else f"Found {open_count} open complaint(s)"
            }
            
        except Exception as e:
            app_log.error(f"[VALIDATION] Error checking complaints: {e}")
            return {
                "valid": False,
                "open_count": -1,
                "error": f"Exception: {str(e)}"
            }

    def check_open_workitems(self):
        """
        Check for open workitems.
        Must be 0 open workitems.
        """
        # Ensure we are on the Work Items tab
        self._click_tab("Work")

        try:
            # Find all workitem records
            workitem_cards = self.driver.find_elements(By.XPATH, "//div[contains(@class, 'work-item-record')]")
            
            open_workitems = []
            for card in workitem_cards:
                try:
                    status_element = card.find_element(By.XPATH, ".//div[starts-with(@class, 'status-badge')]")
                    status = status_element.text.strip()
                    
                    if status.lower() not in ['complete', 'closed', 'cancelled']:
                        open_workitems.append(status)
                except NoSuchElementException:
                     # Retry for stale element
                    retries = 3
                    found = False
                    for _ in range(retries):
                        try:
                            status_element = card.find_element(By.XPATH, ".//div[starts-with(@class, 'status-badge')]")
                            status = status_element.text.strip()
                            if status.lower() not in ['complete', 'closed', 'cancelled']:
                                open_workitems.append(status)
                            found = True
                            break
                        except (NoSuchElementException, StaleElementReferenceException):
                            time.sleep(1)
                    
                    if not found:
                        # If no status element, assume it's open
                        open_workitems.append("Unknown")
                        app_log.debug("[VALIDATION] Found workitem card without status")
                        break
            
            open_count = len(open_workitems)
            is_valid = open_count == 0
            
            if not is_valid:
                app_log.debug(f"[VALIDATION] Found {open_count} open workitem(s)")
            
            return {
                "valid": is_valid,
                "open_count": open_count,
                "error": None if is_valid else f"Found {open_count} open workitem(s)"
            }
            
        except Exception as e:
            app_log.error(f"[VALIDATION] Error checking workitems: {e}")
            return {
                "valid": False,
                "open_count": -1,
                "error": f"Exception: {str(e)}"
            }

    def validate_vehicle(self, mva: str):
        """
        Perform all validations for a vehicle.
        
        Args:
            mva: The MVA number being validated
            
        Returns:
            dict: {
                "mva": str,
                "passed": bool,
                "lighthouse": dict,
                "complaints": dict,
                "workitems": dict,
                "failure_reasons": list
            }
        """

        # Visual Header
        audit_log.info("=" * 26)
        audit_log.info(f"TESTING MVA: {mva}")
        audit_log.info("=" * 26)
        
        # Step 1: Lighthouse (Used to verify MVA existence)
        lighthouse_result = self.check_lighthouse_status()
        
        # Check for Invalid MVA (Lighthouse field missing)
        if not lighthouse_result["valid"] and "not found" in (lighthouse_result["error"] or "").lower():
            audit_log.info(f"Lighthouse Status Check... Failed (MVA Not Found / Invalid MVA)")
            audit_log.info("***OVER-ALL RESULT: FAIL (Invalid MVA)***")
            
            return {
                "mva": mva,
                "passed": False,
                "lighthouse": lighthouse_result,
                "complaints": {"valid": False, "open_count": 0, "error": "Skipped"},
                "workitems": {"valid": False, "open_count": 0, "error": "Skipped"},
                "failure_reasons": ["Invalid MVA - No results found"]
            }

        # If MVA exists, proceed with normal validation
        if lighthouse_result["valid"]:
            audit_log.info(f"Lighthouse Status Check... {lighthouse_result['actual_value']} (Success)")
        else:
            error_msg = lighthouse_result['actual_value'] or lighthouse_result['error']
            audit_log.info(f"Lighthouse Status Check... Failed ({error_msg})")
        
        # Step 2: Complaints
        complaints_result = self.check_open_complaints()
        if complaints_result["valid"]:
            audit_log.info(f"Open Complaints Check... {complaints_result['open_count']} Open (Success)")
        else:
            audit_log.info(f"Open Complaints Check... Failed ({complaints_result['open_count']} Open)")

        # Step 3: Workitems
        workitems_result = self.check_open_workitems()
        if workitems_result["valid"]:
            audit_log.info(f"Open Workitems Check... {workitems_result['open_count']} Open (Success)")
        else:
            audit_log.info(f"Open Workitems Check... Failed ({workitems_result['open_count']} Open)")
        
        # Collect failure reasons
        failure_reasons = []
        
        if not lighthouse_result["valid"]:
            failure_reasons.append(f"Lighthouse: {lighthouse_result['error']}")
        
        if not complaints_result["valid"]:
            failure_reasons.append(f"Complaints: {complaints_result['error']}")
        
        if not workitems_result["valid"]:
            failure_reasons.append(f"Workitems: {workitems_result['error']}")
        
        # Overall pass/fail
        passed = len(failure_reasons) == 0
        
        result = {
            "mva": mva,
            "passed": passed,
            "lighthouse": lighthouse_result,
            "complaints": complaints_result,
            "workitems": workitems_result,
            "failure_reasons": failure_reasons
        }
        
        if passed:
            audit_log.info(f"***OVER-ALL RESULT: PASS***")
        else:
            audit_log.info(f"***OVER-ALL RESULT: FAIL***")
        
        return result
