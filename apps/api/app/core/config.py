from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://coldchain:coldchain@localhost:5432/coldchain"
    redis_url: str = "redis://localhost:6379/0"
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    shipments: int = 50
    off_route_km: float = 2.0


settings = Settings()
