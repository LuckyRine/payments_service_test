from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://payments:payments@postgres:5432/payments"
    rabbitmq_url: str = "amqp://guest:guest@rabbitmq:5672/"
    api_key: str
    api_v1_prefix: str = "/api/v1"
    # outbox relay
    outbox_poll_interval: float = 1.0
    outbox_batch_size: int = 50

    # webhook
    webhook_max_retries: int = 3
    webhook_timeout: float = 10.0
    webhook_backoff_base: float = 0.5

    # processing emulation
    process_min_seconds: int = 2
    process_max_seconds: int = 5
    process_failure_rate: float = 0.10

    # rabbit
    payments_new_queue_name: str = "payments.new"
    payments_dlq_queue_name: str = "payments.dlq"
    payments_retry_queue_name: str = "payments.retry"


settings = Settings()