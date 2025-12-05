# Vehicle Status Checker

Python Selenium automation script for validating vehicle statuses in the Compass web application.

## Overview

This script automates the validation of Motor Vehicle Assets (MVAs) by:
1. Reading MVA numbers from a CSV file
2. Logging into the Compass application via Microsoft Auth
3. Searching for each MVA
4. Validating specific status fields (Lighthouse, Complaints, Workitems)
5. Logging detailed PASS/FAIL results

## Project Structure

```
VehicleStatusChecker/
├── VehicleStatusChecker.py      # Main automation script
├── VehicleDashboardPage.py      # Page object for vehicle validation
├── login_page.py                # Page object for login flow
├── home_page.py                 # Page object for home page
├── mva_input_page.py            # Page object for MVA search
├── mvas.csv                     # Input file with MVA numbers
├── config.json                  # Configuration file
├── requirements.txt             # Python dependencies
├── core/
│   ├── __init__.py
│   └── navigator.py             # Navigation utility
└── utils/
    ├── __init__.py
    ├── logger.py                # Logging utility
    ├── ui_helpers.py            # Selenium helper functions
    └── project_paths.py         # Path management utility
```

## Requirements

- Python 3.7+
- Chrome browser
- ChromeDriver (automatically managed by webdriver-manager)

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Update credentials in `VehicleStatusChecker.py`:
```python
USERNAME = "your.email@company.com"
PASSWORD = "your_password"
WWID = "your_wwid"
```

**Note:** For production use, store credentials in environment variables or a secure config file.

## Input File Format

The `mvas.csv` file should contain one MVA number per line (no header):

```
MVA001
MVA002
MVA003
```

## Validation Rules

### 1. Lighthouse Status
- **Requirement:** Must be exactly "Rentable"
- **Failure:** Any other value (e.g., "Not Rentable", "Unknown")

### 2. Open Complaints
- **Requirement:** No open complaints
- **Failure:** Any complaint with status other than "Complete" or "Closed"

### 3. Open Workitems
- **Requirement:** No open workitems
- **Failure:** Any workitem with status other than "Complete"

## Logging Format

The script uses a strict logging format:

```
MM/DD/YYYY HH:MM: [LEVEL] Message
```

Example:
```
12/05/2025 16:45: [INFO] Starting Vehicle Status Checker
12/05/2025 16:45: [INFO] Processing MVA 1/5: MVA001
12/05/2025 16:45: [INFO] MVA MVA001: PASS
12/05/2025 16:45: [ERROR] MVA MVA002: FAIL - Lighthouse: Expected 'Rentable', got 'Not Rentable'
```

### Session Header

Each run prints a distinct session header:

```
================================================================================
                  VEHICLE STATUS CHECKER - NEW SESSION
                           12/05/2025 16:45:30
================================================================================
```

## Usage

Run the script:

```bash
python VehicleStatusChecker.py
```

The script will:
1. Print a session header
2. Read MVAs from `mvas.csv`
3. Log in to Compass
4. Process each MVA sequentially
5. Log PASS/FAIL for each MVA with specific failure reasons
6. Print a summary at the end

## Output

### Console Output
Real-time logging to console with the strict date/time format.

### Log File
All logs are also written to `vehicle_status_checker.log` for later review.

### Summary Report
At the end of execution, a summary is printed:

```
================================================================================
VALIDATION SUMMARY
================================================================================
Total MVAs processed: 5
Passed: 3
Failed: 2

Failed MVAs:
  - MVA002: Lighthouse: Expected 'Rentable', got 'Not Rentable'
  - MVA004: Complaints: Found 1 open complaint(s)
```

## Customization

### Adjusting Wait Times

The script waits 5 seconds after each search for the UI to populate. Adjust this in `VehicleStatusChecker.py`:

```python
# In search_mva function
time.sleep(5)  # Change to desired wait time
```

### Headless Mode

To run Chrome in headless mode (no visible browser), uncomment this line in `VehicleStatusChecker.py`:

```python
options.add_argument('--headless')
```

### XPath Selectors

If the Compass UI changes, update the XPath selectors in `VehicleDashboardPage.py`:

- `check_lighthouse_status()`: Lighthouse field selector
- `check_open_complaints()`: Complaint cards selector
- `check_open_workitems()`: Workitem cards selector

## Troubleshooting

### "Could not find MVA input field"
- The MVA input field selector may have changed
- Update the `CANDIDATES` list in `mva_input_page.py`

### "Lighthouse field not found"
- The vehicle dashboard may not have loaded
- Increase wait time in `search_mva()` function
- Check XPath selector in `VehicleDashboardPage.py`

### Login failures
- Verify credentials are correct
- Check if Microsoft Auth flow has changed
- Update selectors in `login_page.py` if needed

### Workitems not detected
- Workitems may be on a separate tab that needs to be clicked
- Add tab navigation logic in `VehicleDashboardPage.check_open_workitems()`

## Important Notes

1. **Credentials Security**: Never commit credentials to version control. Use environment variables or a secure vault.

2. **Rate Limiting**: The script processes MVAs sequentially with delays. For large lists, consider batch processing.

3. **Error Handling**: The script continues processing remaining MVAs even if one fails.

4. **Browser Sessions**: The script reuses the login session for all MVAs to improve performance.

## Future Enhancements

- [ ] Load credentials from environment variables
- [ ] Add support for parallel processing
- [ ] Generate HTML report with validation results
- [ ] Add retry logic for transient failures
- [ ] Support for multiple browsers (Firefox, Edge)
- [ ] Email notifications for failed validations

## License

Internal use only - Avis Budget Group

## Support

For issues or questions, contact the Fleet Operations team.
