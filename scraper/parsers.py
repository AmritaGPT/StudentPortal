import logging
import re
from bs4 import BeautifulSoup
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

def parse_profile(html_content: str) -> Dict[str, Any]:
    """
    Parses the profile page from students.amrita.edu.
    Examines HTML structure and extracts student information.
    """
    soup = BeautifulSoup(html_content, 'lxml')
    profile_data = {
        "name": "N/A",
        "roll_number": "N/A",
        "email": "N/A",
        "semester": "N/A",
        "department": "N/A",
        "cgpa": "N/A",
        "program": "N/A"
    }

    try:
        # Locate profile fields. Typical student portals use tables or card views.
        # We look for labels and extract text from sibling cells.
        labels_map = {
            "name": ["name", "student name", "fullname"],
            "roll_number": ["roll no", "roll number", "student roll number", "username"],
            "email": ["email", "e-mail", "student email"],
            "semester": ["semester", "sem"],
            "department": ["department", "dept", "branch", "specialization"],
            "cgpa": ["cgpa", "gpa", "cumulative grade point average"],
            "program": ["program", "course", "degree"]
        }

        # Method 1: Look at all table rows (supporting both 2-column and 4-column key-value pairs)
        rows = soup.find_all('tr')
        for row in rows:
            cells = [c.get_text(strip=True) for c in row.find_all(['td', 'th'])]
            for i in range(0, len(cells) - 1, 2):
                label = cells[i].lower().replace(':', '').strip()
                val = cells[i+1].strip()
                for field, keywords in labels_map.items():
                    if label in keywords:
                        profile_data[field] = val

        # Method 2: Try form fields or generic spans/divs if tables are not found
        if profile_data["name"] == "N/A":
            for label_name, keywords in labels_map.items():
                for kw in keywords:
                    elem = soup.find(text=re.compile(rf'^\s*{kw}\s*$', re.IGNORECASE))
                    if elem:
                        parent = elem.parent
                        # find next sibling text or input field
                        sibling = parent.find_next_sibling()
                        if sibling:
                            profile_data[label_name] = sibling.get_text(strip=True)
                            break

    except Exception as e:
        logger.error(f"Error parsing profile HTML: {e}")
        
    return profile_data


def parse_attendance(html_content: str) -> List[Dict[str, Any]]:
    """
    Parses the class attendance page from students.amrita.edu.
    """
    soup = BeautifulSoup(html_content, 'lxml')
    courses = []

    try:
        table = soup.find('table', {'id': 'home_tab'})
        if not table:
            table = soup.find('table')
            
        if table:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if len(cells) >= 10:
                    sl_no = cells[0].get_text(strip=True)
                    if sl_no.isdigit():
                        course_cell = cells[2]
                        for br in course_cell.find_all('br'):
                            br.replace_with('\n')
                        course_text = course_cell.get_text('\n', strip=True)
                        course_lines = [line.strip() for line in course_text.split('\n') if line.strip()]
                        
                        code = course_lines[0] if len(course_lines) > 0 else "N/A"
                        name = course_lines[1] if len(course_lines) > 1 else "N/A"
                        
                        total_str = cells[4].get_text(strip=True)
                        present_str = cells[5].get_text(strip=True)
                        absent_str = cells[7].get_text(strip=True)
                        pct_str = cells[8].get_text(strip=True)
                        
                        courses.append({
                            "code": code,
                            "name": name,
                            "attended": int(present_str) if present_str.isdigit() else 0,
                            "total": int(total_str) if total_str.isdigit() else 0,
                            "percentage": float(pct_str) if pct_str.replace('.', '', 1).isdigit() else 0.0
                        })
    except Exception as e:
        logger.error(f"Error parsing class attendance: {e}")
        
    return courses


def parse_gatepass(html_content: str) -> List[Dict[str, Any]]:
    """
    Parses gatepass records (outpass/homepass) from hostel/index.
    """
    soup = BeautifulSoup(html_content, 'lxml')
    gatepasses = []

    try:
        table = soup.find('table', {'id': 'home_tab'})
        if not table:
            tables = soup.find_all('table')
            for t in tables:
                headers = [th.get_text(strip=True).lower() for th in t.find_all(['th', 'td'])]
                if any("pass name" in h or "from" in h or "level status" in h for h in headers):
                    table = t
                    break
                    
        if table:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 6:
                    id_text = cells[0].get_text(strip=True)
                    if id_text.isdigit():
                        gatepasses.append({
                            "id": id_text,
                            "type": cells[1].get_text(strip=True),
                            "from_time": cells[2].get_text(strip=True),
                            "to_time": cells[3].get_text(strip=True),
                            "level_status": cells[4].get_text(strip=True),
                            "final_status": cells[5].get_text(strip=True),
                            "created_on": cells[6].get_text(strip=True) if len(cells) > 6 else "N/A"
                        })
    except Exception as e:
        logger.error(f"Error parsing gatepass: {e}")

    return gatepasses


def parse_incidents(html_content: str) -> List[Dict[str, Any]]:
    """
    Parses incident history records from client/incidents.
    """
    soup = BeautifulSoup(html_content, 'lxml')
    incidents = []

    try:
        table = soup.find('table', {'id': 'table_pass_list'})
        if not table:
            tables = soup.find_all('table')
            for t in tables:
                headers = [th.get_text(strip=True).lower() for th in t.find_all(['th', 'td'])]
                if any("incident date" in h or "reported on" in h or "type" in h for h in headers):
                    table = t
                    break
                    
        if table:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 5:
                    sl_no = cells[0].get_text(strip=True)
                    if sl_no.isdigit():
                        incidents.append({
                            "id": sl_no,
                            "title": cells[1].get_text(strip=True),
                            "type": cells[2].get_text(strip=True),
                            "incident_date": cells[3].get_text(strip=True),
                            "reported_on": cells[4].get_text(strip=True)
                        })
    except Exception as e:
        logger.error(f"Error parsing incidents: {e}")

    return incidents


def parse_complaints(html_content: str) -> List[Dict[str, Any]]:
    """
    Parses complaints/grievances page from students.amrita.edu.
    """
    soup = BeautifulSoup(html_content, 'lxml')
    complaints = []

    try:
        # 1. Search specifically for the home_tab table id
        table = soup.find('table', {'id': 'home_tab'})
        
        # 2. Fallback to search general tables
        if not table:
            tables = soup.find_all('table')
            for t in tables:
                headers = [th.get_text(strip=True).lower() for th in t.find_all(['th', 'td'])]
                if any("complaint" in h or "grievance" in h or "id" in h for h in headers):
                    table = t
                    break
            if not table and tables:
                table = tables[-1]

        if table:
            rows = table.find_all('tr')
            for row in rows:
                cells = [c.get_text(strip=True) for c in row.find_all(['td', 'th'])]
                if len(cells) >= 3:
                    id_val = cells[0]
                    if id_val.isdigit():
                        complaints.append({
                            "id": id_val,
                            "date": "N/A",  # Date not present in this specific table columns
                            "subject": cells[1], # Category
                            "status": "Submitted", # Default state
                            "remarks": cells[2] # Reason / details description
                        })
    except Exception as e:
        logger.error(f"Error parsing complaints HTML: {e}")

    return complaints
