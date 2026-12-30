"""Export the FastAPI contract without starting the application lifespan."""

import json

from argus_server.app import create_app
from argus_server.settings import Settings

if __name__ == "__main__":
    print(json.dumps(create_app(Settings.model_construct()).openapi(), indent=2))
