
import asyncio
from app.main import app


# if __name__ == "__main__":
#     # uvicorn.run(app=get_app())
#     app()
if __name__ == "__main__":
    asyncio.run(app())