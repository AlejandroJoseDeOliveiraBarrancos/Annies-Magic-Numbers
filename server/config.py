from pathlib import Path
from pydantic import BaseModel
import os

class Settings(BaseModel):
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", "data"))
    SALES_CHUNKSIZE: int = int(os.getenv("SALES_CHUNKSIZE", "500000"))
    JWT_SECRET: str = os.getenv("JWT_SECRET", "change")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))

settings = Settings()