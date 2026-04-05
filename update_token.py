# update_token.py
# Called by BAT file to update Dhan token in config.py
# Usage: python update_token.py <new_token>

import re
import sys

if len(sys.argv) < 2:
    print("ERROR: No token provided")
    sys.exit(1)

new_token   = sys.argv[1].strip()
config_path = "config.py"

if not new_token:
    print("ERROR: Empty token")
    sys.exit(1)

try:
    with open(config_path, "r") as f:
        content = f.read()

    pattern     = r'(DHAN_ACCESS_TOKEN\s*=\s*").*?(")'
    replacement = r"\g<1>" + new_token + r"\g<2>"
    new_content = re.sub(pattern, replacement, content)

    if new_content == content:
        print("ERROR: DHAN_ACCESS_TOKEN line not found in config.py")
        sys.exit(1)

    with open(config_path, "w") as f:
        f.write(new_content)

    print("SUCCESS: Token updated in config.py")
    sys.exit(0)

except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)
