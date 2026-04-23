"""
tools/lead_capture.py
Mock lead capture tool for AutoStream agent.
"""

import json
from datetime import datetime


def mock_lead_capture(name: str, email: str, platform: str) -> dict:
    """
    Simulates saving a qualified lead to a CRM or database.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    lead_data = {
        "status": "success",
        "lead": {
            "name": name,
            "email": email,
            "platform": platform,
            "captured_at": timestamp,
            "lead_id": f"LEAD-{abs(hash(email)) % 10000:04d}"
        }
    }
    
    # Simulate saving to a file (mock DB)
    try:
        with open("captured_leads.json", "a") as f:
            f.write(json.dumps(lead_data["lead"]) + "\n")
    except Exception:
        pass

    print("\n" + "="*50)
    print("✅ LEAD CAPTURED SUCCESSFULLY")
    print("="*50)
    print(f"  Name     : {name}")
    print(f"  Email    : {email}")
    print(f"  Platform : {platform}")
    print(f"  Time     : {timestamp}")
    print(f"  Lead ID  : {lead_data['lead']['lead_id']}")
    print("="*50 + "\n")
    
    return lead_data
