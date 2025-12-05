"""
VehicleDashboardPage - Page Object for validating vehicle status in Compass.

This module contains methods to validate:
1. Lighthouse status (must be "Rentable")
2. Open complaints (must have none)
3. Open workitems (must have none)
"""

from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, TimeoutException

from utils.logger import log
from utils.ui_helpers import find_element, safe_wait


class VehicleDashboardPage:
    """Page object for vehicle dashboard validation."""

    def __init__(self, driver):
        self.driver = driver

    def check_lighthouse_status(self):
        """
        Validate that the Lighthouse field shows 'Rentable'.
        
        Returns:
            dict: {"valid": bool, "actual_value": str or None, "error": str or None}
        """
        try:
            # XPath to find "Lighthouse" label and get its sibling value
            lighthouse_xpath = (
                "//div[contains(@class, 'fleet-operations-pwa__vehicle-property-name__') "
                "and normalize-space(text())='Lighthouse']"
                "/following-sibling::div[contains(@class, 'fleet-operations-pwa__vehicle-property-value__')]"
            )
            
            lighthouse_element = safe_wait(
                self.driver,
                5,
                lambda d: d.find_element(By.XPATH, lighthouse_xpath),
                desc="Lighthouse value"
            )
            
            if not lighthouse_element:
                log.warning("[VALIDATION] Lighthouse field not found")
                return {
                    "valid": False,
                    "actual_value": None,
                    "error": "Lighthouse field not found"
                }
            
            actual_value = lighthouse_element.text.strip()
            log.info(f"[VALIDATION] Lighthouse status: {actual_value}")
            
            is_valid = actual_value == "Rentable"
            
            return {
                "valid": is_valid,
                "actual_value": actual_value,
                "error": None if is_valid else f"Expected 'Rentable', got '{actual_value}'"
            }
            
        except TimeoutException:
            log.warning("[VALIDATION] Timeout waiting for Lighthouse field")
            return {
                "valid": False,
                "actual_value": None,
                "error": "Timeout waiting for Lighthouse field"
            }
        except Exception as e:
            log.error(f"[VALIDATION] Error checking Lighthouse status: {e}")
            return {
                "valid": False,
                "actual_value": None,
                "error": f"Exception: {str(e)}"
            }

    def check_open_complaints(self):
        """
        Check for open complaints. Any complaint card with status other than 
        'Complete' or 'Closed' is considered a failure.
        
        Returns:
            dict: {"valid": bool, "open_count": int, "error": str or None}
        """
        try:
            # Find all complaint cards
            complaint_cards = self.driver.find_elements(
                By.XPATH,
                "//div[contains(@class, 'fleet-operations-pwa__complaint-record__')]"
            )
            
            if not complaint_cards:
                log.info("[VALIDATION] No complaint cards found - PASS")
                return {
                    "valid": True,
                    "open_count": 0,
                    "error": None
                }
            
            # Check status of each complaint
            open_complaints = []
            for card in complaint_cards:
                try:
                    status_element = card.find_element(
                        By.XPATH,
                        ".//div[contains(@class, 'fleet-operations-pwa__complaint-status__')]"
                    )
                    status = status_element.text.strip()
                    
                    # Consider anything other than Complete/Closed as "open"
                    if status.lower() not in ['complete', 'closed']:
                        open_complaints.append(status)
                        log.info(f"[VALIDATION] Found open complaint with status: {status}")
                        
                except NoSuchElementException:
                    # If no status element, assume it's open
                    open_complaints.append("Unknown")
                    log.warning("[VALIDATION] Found complaint card without status")
            
            open_count = len(open_complaints)
            is_valid = open_count == 0
            
            if not is_valid:
                log.warning(f"[VALIDATION] Found {open_count} open complaint(s)")
            
            return {
                "valid": is_valid,
                "open_count": open_count,
                "error": None if is_valid else f"Found {open_count} open complaint(s)"
            }
            
        except Exception as e:
            log.error(f"[VALIDATION] Error checking complaints: {e}")
            return {
                "valid": False,
                "open_count": -1,
                "error": f"Exception: {str(e)}"
            }

    def check_open_workitems(self):
        """
        Check for open workitems. Any workitem with status other than 'Complete' 
        is considered a failure.
        
        Note: If workitems are on a separate tab, you may need to click that tab first.
        This implementation assumes they're visible on the current view.
        
        Returns:
            dict: {"valid": bool, "open_count": int, "error": str or None}
        """
        try:
            # Find all workitem/scan record cards
            workitem_cards = self.driver.find_elements(
                By.XPATH,
                "//div[contains(@class, 'fleet-operations-pwa__scan-record__')]"
            )
            
            if not workitem_cards:
                log.info("[VALIDATION] No workitem cards found - PASS")
                return {
                    "valid": True,
                    "open_count": 0,
                    "error": None
                }
            
            # Check status of each workitem
            open_workitems = []
            for card in workitem_cards:
                try:
                    status_element = card.find_element(
                        By.XPATH,
                        ".//div[contains(@class, 'fleet-operations-pwa__scan-record-header-title-right__')]"
                    )
                    status = status_element.text.strip()
                    
                    # Only "Complete" is acceptable
                    if status.lower() != 'complete':
                        open_workitems.append(status)
                        log.info(f"[VALIDATION] Found open workitem with status: {status}")
                        
                except NoSuchElementException:
                    # If no status element, assume it's open
                    open_workitems.append("Unknown")
                    log.warning("[VALIDATION] Found workitem card without status")
            
            open_count = len(open_workitems)
            is_valid = open_count == 0
            
            if not is_valid:
                log.warning(f"[VALIDATION] Found {open_count} open workitem(s)")
            
            return {
                "valid": is_valid,
                "open_count": open_count,
                "error": None if is_valid else f"Found {open_count} open workitem(s)"
            }
            
        except Exception as e:
            log.error(f"[VALIDATION] Error checking workitems: {e}")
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
        log.info(f"[VALIDATION] Starting validation for MVA: {mva}")
        
        # Perform all checks
        lighthouse_result = self.check_lighthouse_status()
        complaints_result = self.check_open_complaints()
        workitems_result = self.check_open_workitems()
        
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
            log.info(f"[VALIDATION] MVA {mva}: PASS")
        else:
            log.warning(f"[VALIDATION] MVA {mva}: FAIL - {', '.join(failure_reasons)}")
        
        return result
