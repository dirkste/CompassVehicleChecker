import json
import time
import pytest
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By

from selenium.webdriver.support import expected_conditions as EC


from core.navigator import Navigator
from utils.project_paths import ProjectPaths
from utils.logger import app_log
from utils.ui_helpers import click_element, safe_wait, send_text


class LoginPage:
    def __init__(self, driver):
        self.driver = driver

        # Use centralized path management
        config_path = ProjectPaths.get_config_path()
        with open(config_path, "r") as f:
            config = json.load(f)
            self.delay_seconds = config.get("delay_seconds", 4)

    def is_logged_in(self):
        """Check if Compass Mobile session is already authenticated."""
        
        app_log.info(f"[DEBUG] inside is_logged_in")
        elems = self.driver.find_elements(By.XPATH, "//span[contains(text(),'Compass Mobile')]")
        return len(elems) > 0

    def ensure_logged_in(self, username: str, password: str, login_id: str):
        # Always navigate first
        Navigator(self.driver).go_to(
            "https://avisbudget.palantirfoundry.com/multipass/login", label="Login page"
        )

        if self.is_logged_in():
            app_log.info("[LOGIN] Session already authenticated - reusing it.")
            return {"status": "ok"}
        else:
            app_log.info("[LOGIN] No active session - performing login()...")
            return self.login(username, password, login_id)

    def enter_wwid(self, login_id: str):
        """Actually type and submit the WWID once."""
        try:
            safe_wait(
                self.driver,
                10,
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "input[class*='fleet-operations-pwa__text-input__']")
                ),
                desc="WWID input"
            )

        except TimeoutException:
            app_log.warning(f"[LOGIN][WARN] Timed out waiting for WWID field")
            return {"status": "failed", "reason": "wwid_field_timeout"}

        try:
            # Use send_text for the actual entry
            if not send_text(
                self.driver,
                (By.CSS_SELECTOR, "input[class*='fleet-operations-pwa__text-input__']"),
                login_id,
            ):
                return {"status": "failed", "reason": "wwid_entry_failed"}

            # Press Enter (special key -> keep raw)
            self.driver.find_element(
                By.CSS_SELECTOR, "input[class*='fleet-operations-pwa__text-input__']"
            )
            if not click_element(self.driver, (By.XPATH, "//button[.//span[normalize-space()='Submit']]")):
                app_log.warning(f"[LOGIN][WARN] Could not click WWID submit button")
                return {"status": "failed", "reason": "wwid_submit_failed"}
            app_log.info(f"[LOGIN] WWID submitted via button")
            return {"status": "ok"}
            # time.sleep(5)


        except Exception as e:
            app_log.error(f"[LOGIN][ERROR] Unexpected error entering WWID: {e}")
            return {"status": "failed", "reason": "exception"}

    def login(self, username: str, password: str, login_id: str):
        """Perform login flow: email -> password -> stay signed in"""
        # Navigation via Navigator (SRP)
        
        app_log.info(f"[DEBUG] inside login()")
        Navigator(self.driver).go_to(
            "https://avisbudget.palantirfoundry.com/multipass/login", label="Login page"
        )

        # --- Email ---
        email_field = safe_wait(
            self.driver,
            10,
            EC.presence_of_element_located((By.NAME, "loginfmt")),
            "email_field",
        )
        if not email_field:
            app_log.warning(f"[LOGIN] Email field not found (timeout)")
            return {"status": "failed", "reason": "timeout_email_field"}

        app_log.info(f"[LOGIN] Typing email: {username}")
        email_field.send_keys(username)

        ## Click Next button to proceed to password
        app_log.info(f"[LOGIN] Clicking Next button after email")

        if not click_element(self.driver, (By.ID, "idSIButton9")):            
            return {"status": "failed", "reason": "timeout_next_button"}
        # --- Password ---
        password_field = safe_wait(
            self.driver,
            10,
            EC.presence_of_element_located((By.NAME, "passwd")),
            "password_field",
        )

        

        if not password_field:
            app_log.warning(f"[LOGIN] Password field not found (timeout)")
            return {"status": "failed", "reason": "timeout_password_field"}

        app_log.info(f"[LOGIN] Typing password")
        password_field.send_keys(password)
        app_log.info(f"[LOGIN] Password entered")

        app_log.info("[LOGIN] Clicking Sign in after password")
        
        # Retry logic for Sign in button (MS login can refresh the page)
        max_retries = 3
        for attempt in range(max_retries):
            try:
                if click_element(self.driver, (By.ID, "idSIButton9"), desc="Sign in button"):
                    break
                
                if attempt < max_retries - 1:
                    app_log.debug(f"[LOGIN] Sign in button click attempt {attempt + 1} failed, retrying...")
                    time.sleep(1)
                else:
                    return {"status": "failed", "reason": "click_password_next"}
            except Exception as e:
                if attempt < max_retries - 1:
                    app_log.debug(f"[LOGIN] Sign in button exception on attempt {attempt + 1}: {e}, retrying...")
                    time.sleep(1)
                else:
                    app_log.error(f"[LOGIN] Sign in button failed after {max_retries} attempts")
                    return {"status": "failed", "reason": "click_password_next"}

        app_log.info(f"[LOGIN] Clicked Sign in appears to have worked")
        time.sleep(2)

        # --- Stay signed in? ---
        no_btn = safe_wait(
            self.driver,
            3,
            EC.element_to_be_clickable((By.ID, "idBtn_Back")),
            "stay_signed_in_no",
        )
        if no_btn:
            app_log.info(f"[LOGIN] Dismissing 'Stay signed in?' dialog with No")
            no_btn.click()
            time.sleep(1)
        else:
            app_log.info(f"[LOGIN] 'Stay signed in?' dialog not shown")

        return {"status": "ok"}

    def go_to_mobile_home(self):
        """Navigate from Foundry to Compass Mobile tab and verify WWID screen appears."""
        mobile_btn = safe_wait(
            self.driver,
            10,
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    "//a[@role='button']//span[normalize-space()='Compass Mobile']",
                )
            ),
            "compass_mobile_button",
        )

        if not mobile_btn:
            app_log.warning(f"[LOGIN][WARN] Compass Mobile button not found")
            return {"status": "failed", "reason": "compass_mobile_button_missing"}

        # Save current tab count
        prev_tabs = len(self.driver.window_handles)

        app_log.info(f"[LOGIN] Clicking Compass Mobile button")
        mobile_btn.click()

        safe_wait(
            self.driver,
            10,
            lambda d: len(d.window_handles) > prev_tabs,
            desc="New tab to open"
        )


        # Confirm new tab appeared
        curr_tabs = len(self.driver.window_handles)
        if curr_tabs <= prev_tabs:
            app_log.warning(
                "[LOGIN][WARN] No new tab detected after clicking Compass Mobile"
            )
            return {"status": "failed", "reason": "no_new_tab"}

        # Switch to newest tab
        self.driver.switch_to.window(self.driver.window_handles[-1])
        app_log.info(f"[LOGIN] Switched to Compass Mobile tab")

        # Verify WWID field exists
        wwid_field = safe_wait(
            self.driver,
            10,
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "input[class*='fleet-operations-pwa__text-input__']")
            ),
            "wwid_input_field",
        )
        if not wwid_field:
            app_log.warning(
                "[LOGIN][WARN] WWID input not found after Compass Mobile launch"
            )
            return {"status": "failed", "reason": "wwid_field_missing"}

        app_log.info(f"[LOGIN] WWID input field detected")
        return {"status": "ok"}

    def ensure_user_context(self, login_id: str):
        """Ensure WWID is entered once Compass Mobile is loaded."""
        app_log.info(f"[LOGIN] Proceeding to WWID entry")
        return self.enter_wwid(login_id)

    def ensure_ready(self, username: str, password: str, login_id: str):
        """
        High-level pretest setup:
        1) ensure_logged_in
        2) go_to_mobile_home
        3) ensure_user_context(WWID)
        """
        app_log.info(f"[DEBUG] before ensure_logged_in")

        res = self.ensure_logged_in(username, password, login_id)
        app_log.debug(f"[LOGIN] ensure_logged_in -> {res}")
        time.sleep(self.delay_seconds)
        if res["status"] != "ok":
            return res

        res = self.go_to_mobile_home()
        if res["status"] != "ok":
            return res

        res = self.ensure_user_context(login_id)
        return res
