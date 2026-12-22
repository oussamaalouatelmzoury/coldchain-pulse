from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://coldchain:coldchain@localhost:5432/coldchain"
    # Tests open a fresh connection per event loop instead of pooling across loops
    database_null_pool: bool = False
    redis_url: str = "redis://localhost:6379/0"
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    # Tests feed the ingestor directly instead of subscribing to MQTT
    run_ingestor: bool = True
    shipments: int = 50
    off_route_km: float = 2.0

    # Production: comma-separated web origins allowed to call the API (GitHub Pages)
    cors_origins: str = ""
    # Delete telemetry older than this many hours (0 = keep everything)
    retention_hours: int = 0

    # Auth: set a long random JWT_SECRET in production
    jwt_secret: str = "dev-only-change-me"
    token_ttl_minutes: int = 480
    demo_operator_password: str = "operator-demo"
    demo_viewer_password: str = "viewer-demo"
    # AI assistant limits: per user, and a global daily cap that protects the LLM quota
    assistant_per_minute: int = 5
    assistant_per_day: int = 200

    # Any OpenAI-compatible chat completions API. Default: Google Gemini.
    llm_api_key: str = ""
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    llm_model: str = "gemini-3.5-flash-lite"
    llm_fallback_model: str = "gemini-2.5-flash"  # used when the main model is overloaded


settings = Settings()
