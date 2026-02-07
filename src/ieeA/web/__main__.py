"""Entry point for running the web server with `python -m ieeA.web`."""

import uvicorn

from .main import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
