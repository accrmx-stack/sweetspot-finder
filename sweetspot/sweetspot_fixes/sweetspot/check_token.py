# check_token.py
# Called by BAT file to check Dhan token status
# Exit code 0 = token OK, Exit code 1 = missing/expired

import re
import sys

try:
    with open("config.py", "r") as f:
        content = f.read()

    match = re.search(r'DHAN_ACCESS_TOKEN\s*=\s*"(.*?)"', content)
    if match:
        token = match.group(1).strip()
        if token and token.startswith("eyJ") and len(token) > 50:
            sys.exit(0)

    sys.exit(1)

except Exception as e:
    sys.exit(1)
