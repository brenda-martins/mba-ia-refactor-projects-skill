"""Configuração da aplicação — todas as opções vêm de variáveis de ambiente."""

import os
import secrets


class Settings:
    def __init__(self, secret_key, database_path, debug, cors_origins, admin_token, port):
        self.secret_key = secret_key
        self.database_path = database_path
        self.debug = debug
        self.cors_origins = cors_origins
        self.admin_token = admin_token
        self.port = port

    @classmethod
    def from_env(cls):
        environment = os.getenv("APP_ENV", "development")
        secret_key = os.getenv("APP_SECRET_KEY")
        if not secret_key:
            if environment == "production":
                raise RuntimeError("APP_SECRET_KEY é obrigatório em produção")
            secret_key = secrets.token_hex(32)

        origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()]

        return cls(
            secret_key=secret_key,
            database_path=os.getenv("DATABASE_PATH", "loja.db"),
            debug=os.getenv("APP_DEBUG", "0") == "1",
            cors_origins=origins,
            admin_token=os.getenv("ADMIN_TOKEN") or None,
            port=int(os.getenv("PORT", "5000")),
        )
