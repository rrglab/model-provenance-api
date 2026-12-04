"""Entry point for running the API server directly."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("model_provenance_api.api:app", host="127.0.0.1", port=8000, reload=False)
