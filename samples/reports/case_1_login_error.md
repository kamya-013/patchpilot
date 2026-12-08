# Invalid session token error displayed upon sign in

## Problem Description
When attempting to sign in by entering credentials and clicking the Sign In button, the application displays a red error banner with the message 'Error: Invalid session token (401)' instead of navigating to the dashboard.

## Reproduction Steps
1. Enter email and password into the sign in form
2. Click the Sign In button

## Expected Behaviour
User expected to enter the dashboard successfully.

## Actual Behaviour
A red error banner appeared stating 'Error: Invalid session token (401)' and the user remained on the sign in page.

## Evidence
- Uploaded screenshot: `case_1_login_error.png`
- Screenshot shows a sign in form titled 'Sign In - Demo App'
- A red error banner is visible with the exact text: 'Error: Invalid session token (401)'
- Email input field contains 'user@example.com'
- Password input field contains masked text ('********')
- Blue 'Sign In' button is present below the form inputs
- User stated they entered email and password and clicked Sign In

## Uncertainties
- It is unclear whether the backend session handling or token generation is the root cause of the 401 error.
- Exact browser type, version, and operating system are unknown from the screenshot.
- Whether previous cookies or existing sessions conflicted with the new sign in attempt is not visible.
