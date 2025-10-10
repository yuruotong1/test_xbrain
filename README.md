# XBrain Login Test Suite

This project contains automated tests for the login functionality of yy.xbrain.site using Playwright.

## Setup

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Install Playwright browsers:
```bash
playwright install
```

## Running Tests

### Using pytest (recommended):
```bash
# Run all tests
pytest test_case.py

# Run with visible browser (headed mode)
pytest test_case.py --headed

# Run specific test
pytest test_case.py::TestLogin::test_login_success

# Run with slower execution for debugging
pytest test_case.py --headed --slowmo 1000
```

### Using standalone runner:
```bash
python test_case.py
```

## Test Cases

1. **test_login_success**: Tests successful login with valid credentials
2. **test_login_failed_with_empty_credentials**: Tests login failure when no credentials are provided
3. **test_login_failed_with_invalid_username**: Tests login failure with invalid username
4. **test_login_failed_with_invalid_password**: Tests login failure with wrong password

## Configuration

- Update `BASE_URL` in `TestLogin` class if the site URL changes
- Update credential values in test methods with actual valid/invalid test credentials
- Update selectors if the page structure changes

