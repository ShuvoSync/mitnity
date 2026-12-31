"""Docker runs this to see whether the API answers. See docker-compose.prod.yml."""

import os
import sys
import urllib.request

request = urllib.request.Request(
    "http://127.0.0.1:8000/health/",
    headers={
        # Django only answers for its own domain and over HTTPS.
        "Host": os.environ.get("ALLOWED_HOSTS", "localhost").split(",")[0].strip(),
        "X-Forwarded-Proto": "https",
    },
)
try:
    with urllib.request.urlopen(request, timeout=5) as response:
        sys.exit(0 if response.status == 200 else 1)
except OSError as error:
    sys.exit(str(error))
