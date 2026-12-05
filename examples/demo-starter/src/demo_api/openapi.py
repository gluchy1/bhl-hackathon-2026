"""Export the OpenAPI schema used to generate the frontend client: python -m demo_api.openapi"""

import json
import sys
from pathlib import Path

from demo_api.main import create_app

if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "web/openapi.json")
    # no lifespan runs, so no background job threads start
    out.write_text(json.dumps(create_app().openapi(), indent=2) + "\n", encoding="utf-8")
