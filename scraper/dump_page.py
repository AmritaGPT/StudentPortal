import os
import sys
import asyncio
from scraper.client import PortalClient

async def main():
    if len(sys.argv) < 2:
        print("Usage: python dump_page.py <subpath>")
        print("Example: python dump_page.py /client/attendance")
        sys.exit(1)
        
    subpath = sys.argv[1]
    if not subpath.startswith("/"):
        subpath = "/" + subpath
        
    url = f"https://students.amrita.edu{subpath}"
    
    # Run in real mode (mock_mode=False) to fetch real HTML
    client = PortalClient(mock_mode=False)
    
    if not client.has_saved_session():
        print("Error: No saved session cookies found in data/storage_state.json. Please authenticate first.")
        sys.exit(1)
        
    filename = subpath.strip("/").replace("/", "_") + ".html"
    output_dir = "data/raw_html"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, filename)
    
    print(f"Fetching {url} using saved session...")
    try:
        html = await client.fetch_page_html(url)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"Success! HTML saved to {output_path}")
        print(f"Relative path: {os.path.join('data/raw_html', filename)}")
    except Exception as e:
        print(f"Failed to fetch page: {e}")

if __name__ == "__main__":
    asyncio.run(main())
