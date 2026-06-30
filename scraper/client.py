import os
import json
import logging
import asyncio
from typing import Dict, List, Any, Optional
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

# Constants
COOKIES_PATH = "data/storage_state.json"
DATA_DIR = "data"
MOCK_MODE_FILE = "data/mock_mode.txt"

# Ensure data directory exists
os.makedirs(DATA_DIR, exist_ok=True)

class PortalSessionExpired(Exception):
    """Exception raised when the session is expired or invalid."""
    pass

class PortalClient:
    def __init__(self, mock_mode: bool = True):
        self.mock_mode = mock_mode
        self._initialize_mock_mode_flag()

    def _initialize_mock_mode_flag(self):
        """Checks if mock mode has been persisted or set."""
        if os.path.exists(MOCK_MODE_FILE):
            with open(MOCK_MODE_FILE, "r") as f:
                self.mock_mode = f.read().strip() == "True"
        else:
            self.set_mock_mode(self.mock_mode)

    def set_mock_mode(self, enabled: bool):
        self.mock_mode = enabled
        with open(MOCK_MODE_FILE, "w") as f:
            f.write(str(enabled))
        logger.info(f"Mock mode set to: {enabled}")

    def is_mock_mode(self) -> bool:
        return self.mock_mode

    def has_saved_session(self) -> bool:
        if self.mock_mode:
            return os.path.exists(COOKIES_PATH) or True  # Always simulate session in mock mode
        return os.path.exists(COOKIES_PATH)

    async def start_interactive_login(self) -> Dict[str, Any]:
        """
        Launches a headed browser for interactive login.
        Waits for the user to complete login (which redirects back to Amrita portal)
        and then saves the cookies.
        """
        if self.mock_mode:
            logger.info("Mock Login: Creating simulated session state.")
            # Simulate a 2 second delay to show login is working
            await asyncio.sleep(2)
            mock_state = {
                "cookies": [
                    {
                        "name": "PHPSESSID",
                        "value": "mock_php_session_id_xyz123abc",
                        "domain": "students.amrita.edu",
                        "path": "/",
                        "expires": -1,
                        "httpOnly": True,
                        "secure": True
                    }
                ],
                "origins": []
            }
            with open(COOKIES_PATH, "w") as f:
                json.dump(mock_state, f)
            return {"status": "success", "message": "Logged in successfully (MOCK MODE)"}

        # Real Playwright interactive login
        async with async_playwright() as p:
            logger.info("Launching headed browser for Microsoft SSO...")
            # Launch chromium with head to allow user interaction
            browser = await p.chromium.launch(
                headless=False,
                args=["--no-sandbox", "--disable-setuid-sandbox"]
            )
            
            # Setup context
            context = await browser.new_context()
            page = await context.new_page()
            
            # Go to login page
            # my.amrita.edu redirects to Microsoft SSO login
            await page.goto("https://my.amrita.edu/")
            
            logger.info("Browser opened. Waiting for user to complete login and reach student dashboard...")
            
            # We wait for the user to reach the students.amrita.edu dashboard
            # Let's wait up to 120 seconds for this to happen.
            success = False
            for _ in range(120):
                await asyncio.sleep(1)
                current_url = page.url
                cookies = await context.cookies()
                
                # Check if we got redirected back to amrita portal dashboard or have PHPSESSID cookie
                has_session_cookie = any(c['name'] == 'PHPSESSID' for c in cookies)
                
                # A successful login means the URL has redirected away from Microsoft login 
                # and away from the my.amrita.edu landing page, into the student portal dashboard
                # (which is usually on students.amrita.edu or a deeper path on my.amrita.edu)
                is_sso_page = "login.microsoftonline.com" in current_url or "login.microsoft" in current_url
                is_landing_page = (
                    current_url.strip("/") == "https://my.amrita.edu" or 
                    "index/index" in current_url or 
                    "index/login" in current_url or 
                    current_url.endswith("/index.php") or 
                    current_url.endswith("/login.php")
                )
                
                is_authenticated_page = ("students.amrita.edu" in current_url) or ("amrita.edu" in current_url and not is_sso_page and not is_landing_page)
                
                if is_authenticated_page and has_session_cookie:
                    success = True
                    break
                    
                # If page is closed, user aborted
                if page.is_closed():
                    break
            
            if success:
                logger.info("Login detected. Saving session storage state...")
                # Extract and log PHPSESSID to show authentication proof
                cookies = await context.cookies()
                phpsessid = next((c['value'] for c in cookies if c['name'] == 'PHPSESSID'), 'Not Found')
                logger.info(f"Captured PHPSESSID: {phpsessid}")
                # Save storage state (cookies, local storage)
                await context.storage_state(path=COOKIES_PATH)
                await browser.close()
                return {
                    "status": "success", 
                    "message": f"Successfully authenticated. Session PHPSESSID: {phpsessid}"
                }
            else:
                await browser.close()
                raise TimeoutError("Interactive login timed out or browser was closed before completing SSO.")

    async def fetch_page_html(self, url: str) -> str:
        """
        Uses stored session state to load a page headlessly and return its HTML content.
        Raises PortalSessionExpired if session cookies are missing, invalid or expired.
        """
        if self.mock_mode:
            logger.info(f"Mock Fetch: Returning simulated HTML for {url}")
            return self._get_mock_html(url)

        if not os.path.exists(COOKIES_PATH):
            raise PortalSessionExpired("No saved session cookies found. Please login first.")

        async with async_playwright() as p:
            # Headless browser usage
            browser = await p.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-setuid-sandbox"]
            )
            
            # Load stored session
            context = await browser.new_context(storage_state=COOKIES_PATH)
            page = await context.new_page()
            
            try:
                # Go to the requested page
                logger.info(f"Navigating headlessly to {url}...")
                response = await page.goto(url, wait_until="networkidle")
                
                # Check for redirects back to login page
                current_url = page.url
                if "login" in current_url or "sso" in current_url or "microsoft" in current_url:
                    logger.warning("Redirected to login. Session has expired.")
                    raise PortalSessionExpired("Session has expired. Re-authentication is required.")
                    
                # Read content
                html = await page.content()
                
                # Optional: update session state file in case cookies were rotated
                await context.storage_state(path=COOKIES_PATH)
                
                return html
                
            finally:
                await browser.close()

    def _get_mock_html(self, url: str) -> str:
        """Generates realistic mock HTML files representing pages on students.amrita.edu"""
        if "profile" in url.lower() or "personal" in url.lower():
            return """
            <html>
                <body>
                    <div class="profile-card">
                        <table>
                            <tr><th>Name</th><td>Johnathan Doe</td></tr>
                            <tr><th>Roll No</th><td>AM.EN.U4CSE23101</td></tr>
                            <tr><th>Email</th><td>johnathandoe@am.students.amrita.edu</td></tr>
                            <tr><th>Semester</th><td>S6 (Sixth Semester)</td></tr>
                            <tr><th>Department</th><td>Computer Science and Engineering</td></tr>
                            <tr><th>Program</th><td>B.Tech Computer Science</td></tr>
                            <tr><th>CGPA</th><td>8.92</td></tr>
                        </table>
                    </div>
                </body>
            </html>
            """
        elif "attendance" in url.lower():
            return """
            <html>
                <body>
                    <table id="home_tab">
                        <thead>
                            <tr>
                                <th>Sl No</th>
                                <th>Class Name</th>
                                <th>Course</th>
                                <th>Faculty</th>
                                <th>Total</th>
                                <th>Present</th>
                                <th>Duty Leave</th>
                                <th>Absent</th>
                                <th>Percentage</th>
                                <th>Medical</th>
                            </tr>
                            <tr><th>1</th><th>B.Tech.</th><th>23LSE311<br>Life Skills for Engineers IV</th><th>Gayathri B</th><th>48</th><th>39</th><th>0</th><th>9</th><th>81.25</th><th>0</th></tr>
                            <tr><th>2</th><th>B.Tech.</th><th>20CYS311<br>Cyber Forensics</th><th>K.Geetha</th><th>64</th><th>58</th><th>0</th><th>6</th><th>90.63</th><th>0</th></tr>
                            <tr><th>3</th><th>B.Tech.</th><th>20CYS312<br>Principles of Programming Languages</th><th>Nirmalraj J</th><th>66</th><th>57</th><th>0</th><th>9</th><th>86.36</th><th>0</th></tr>
                            <tr><th>4</th><th>B.Tech.</th><th>20CYS313<br>Network Security</th><th>Natarajan S</th><th>45</th><th>43</th><th>0</th><th>2</th><th>95.56</th><th>0</th></tr>
                            <tr><th>5</th><th>B.Tech.</th><th>20CYS314<br>Applied Cryptography</th><th>UDHAYAKUMAR S</th><th>47</th><th>39</th><th>0</th><th>8</th><th>82.98</th><th>0</th></tr>
                        </thead>
                    </table>
                </body>
            </html>
            """
        elif "hostel/index" in url.lower() or "gatepass" in url.lower():
            return """
            <html>
                <body>
                    <table id="home_tab">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Pass Name</th>
                                <th>From</th>
                                <th>To</th>
                                <th>Level Status</th>
                                <th>Final Status</th>
                                <th>Created On</th>
                            </tr>
                            <tr><th>554867</th><th>Out Pass</th><th>2026-06-28 06:00:00</th><th>2026-06-28 18:00:00</th><th>Level 1 Approved</th><th>Pending</th><th>2026-06-25 10:49:23</th></tr>
                            <tr><th>554854</th><th>Out Pass</th><th>2026-06-27 06:00:00</th><th>2026-06-27 18:00:00</th><th>Level 1 Approved</th><th>Pending</th><th>2026-06-25 10:45:24</th></tr>
                            <tr><th>541615</th><th>Home Pass</th><th>2026-05-21 09:30:00</th><th>2026-05-23 06:30:00</th><th>Level 1 Approved</th><th>Approved</th><th>2026-05-21 09:43:52</th></tr>
                        </thead>
                    </table>
                </body>
            </html>
            """
        elif "incidents" in url.lower():
            return """
            <html>
                <body>
                    <table id="table_pass_list">
                        <thead>
                            <tr><td>Sl No.</td><td>Title</td><td>Type</td><td>Incident date</td><td>Reported on</td></tr>
                            <tr>
                                <td>1</td>
                                <td>Wreckage of the common Hostel Property (glass above the door).</td>
                                <td>Property Damage</td>
                                <td>2024-02-13</td>
                                <td>2025-02-19 11:13:46</td>
                            </tr>
                        </thead>
                    </table>
                </body>
            </html>
            """
        elif "complaint" in url.lower() or "grievance" in url.lower():
            return """
            <html>
                <body>
                    <table id="home_tab">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Category</th>
                                <th>Reason</th>
                            </tr>
                            <tr><th>673</th><th>WIFI</th><th>The internet speed has drastically slowed down in recent days, significantly hampering our learning process in the hostel.</th></tr>
                        </thead>
                    </table>
                </body>
            </html>
            """
        else:
            # Generic fallback
            return "<html><body><h1>Amrita Student Portal</h1></body></html>"


if __name__ == "__main__":
    import asyncio
    async def main():
        logging.basicConfig(level=logging.INFO)
        # Create client with mock_mode=False to test real Playwright login
        client = PortalClient(mock_mode=False)
        print("--- CLI Playwright Interactive Login Test ---")
        print("Launching Chromium. Please complete the login in the browser window.")
        try:
            res = await client.start_interactive_login()
            print("Success! Details:", res)
        except Exception as e:
            print("Failed to authenticate:", e)

    asyncio.run(main())
