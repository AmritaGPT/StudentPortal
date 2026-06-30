# Student Portal Scraper and Academic Dashboard

A modern, robust, and modular implementation demonstrating browser session emulation and credentials-caching strategies to scrape personal student portal records (`students.amrita.edu` and `my.amrita.edu`) that rely on Microsoft SSO (Microsoft Entra ID) authentication.

## System Architecture

Instead of writing fragile scrapers that attempt to automate multi-factor authentication (MFA) or login forms directly—which change frequently and present security risks—this application uses the **Interactive SSO Session Pattern**:

1. **Interactive SSO Handshake:** When authentication is requested, the client launches a headed Chromium browser window using Playwright.
2. **User Authentication:** The user logs in normally via Microsoft's official login interface (including completing any MFA checks).
3. **Session Cookie Capture:** The scraper monitors the browser cookies and navigation. As soon as the user is authenticated and receives their `PHPSESSID` session cookie, the backend grabs the entire browser context (cookies & storage state) and saves it locally.
4. **Headless Scrapes:** Subsequent fetches run headlessly in the background, reloading the saved storage context.
5. **Re-authentication Trigger:** If a fetch returns a redirect back to the SSO portal, the session is invalidated, and the dashboard prompts the user to re-authenticate.

## Directory Structure

*   `main.py`: FastAPI server configuration, API routes, background jobs, and static file mounting.
*   `scraper/`:
    *   `client.py`: Controls Playwright browser instances, handles interactive logins, and reads HTML pages.
    *   `parsers.py`: Uses BeautifulSoup to cleanly extract profile data, attendance details, and registered grievances into JSON records.
*   `static/`:
    *   `index.html`: Fully responsive single-page web dashboard using Outfits/Inter typography and standard HTML5 layout.
    *   `style.css`: Modern glassmorphic dark-theme design tokens using custom HSL colors, warnings, status pulses, and transitions.
    *   `app.js`: Tab panel controller, state manager, and AJAX handler.
*   `data/`: Directory where cached HTML parses and session cookies (`storage_state.json`) are stored.

## Running the Application

Ensure you have Python 3.10+ installed.

1.  **Start the server:**
    Run the startup script:
    ```bash
    ./run.sh
    ```
2.  **Open the dashboard:**
    Open your browser and navigate to [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Testing and Mock Mode

To make testing easier without using a live student portal account, the application has a **Mock Mode** enabled by default:
*   In the dashboard, navigate to the **Control Panel**.
*   Toggle **Enable Mock Mode** on/off.
*   When mock mode is enabled:
    *   "Authenticate Session" simulates a successful login.
    *   "Sync Data" generates rich, realistic mock data for S6 CSE attendance and grievance tickets.
*   When mock mode is disabled, the system will open a headed browser window pointing to `https://my.amrita.edu` for real authentication and data parsing.
