"""Configuração da aplicação — lida exclusivamente de variáveis de ambiente."""

import os
import secrets


class Settings:
    def __init__(self, secret_key, database_url, debug, cors_origins, smtp, jwt_max_age, port):
        self.secret_key = secret_key
        self.database_url = database_url
        self.debug = debug
        self.cors_origins = cors_origins
        self.smtp = smtp
        self.jwt_max_age = jwt_max_age
        self.port = port

    @classmethod
    def from_env(cls):
        environment = os.getenv("APP_ENV", "development")
        secret_key = os.getenv("APP_SECRET_KEY")
        if not secret_key:
            if environment == "production":
                raise RuntimeError("APP_SECRET_KEY é obrigatório em produção")
            secret_key = secrets.token_hex(32)

        return cls(
            secret_key=secret_key,
            database_url=os.getenv("DATABASE_URL", "sqlite:///tasks.db"),
            debug=os.getenv("APP_DEBUG", "0") == "1",
            cors_origins=[value.strip() for value in os.getenv("CORS_ORIGINS", "").split(",") if value.strip()],
            smtp={
                "host": os.getenv("SMTP_HOST"),
                "port": int(os.getenv("SMTP_PORT", "587")),
                "user": os.getenv("SMTP_USER"),
                "password": os.getenv("SMTP_PASSWORD"),
            },
            jwt_max_age=int(os.getenv("JWT_MAX_AGE", "3600")),
            port=int(os.getenv("PORT", "5000")),
        )
