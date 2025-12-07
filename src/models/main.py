# main.py

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "api.service:app",   # <-- service.py inside api folder
        host="0.0.0.0",
        port=8000,
        reload=True
    )
