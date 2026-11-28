"""Efeitos colaterais de domínio, isolados dos controllers."""

import logging

logger = logging.getLogger(__name__)


class NotificationService:
    def pedido_criado(self, pedido_id, usuario_id):
        logger.info("pedido.criado", extra={"pedido_id": pedido_id, "usuario_id": usuario_id})

    def status_alterado(self, pedido_id, status):
        logger.info("pedido.status_alterado", extra={"pedido_id": pedido_id, "status": status})
