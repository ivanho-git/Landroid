import os
import sys
from pathlib import Path

import uvicorn
from dotenv import load_dotenv


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent
    backend_path = project_root / "backend"
    
    # Load .env from backend directory
    load_dotenv(dotenv_path=backend_path / ".env")
    
    # Change to backend directory so relative paths work
    os.chdir(backend_path)
    
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
