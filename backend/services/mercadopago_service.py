from __future__ import annotations

import os
from typing import Any

from ..models import Booking, User


DEMO_QR_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAKAAAACgCAIAAAAErfB6AAAABmJLR0QA/wD/AP+gvaeT"
    "AAABKUlEQVR4nO3RQREAIAzAsIF/z0NGHjQKejZ0Ktlz5sw5ewC8VwJEgAiQABEgAiQABEgA"
    "iAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIA"
    "IkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIA"
    "IkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIA"
    "IkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIA"
    "IkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIA"
    "IkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIAIkAARIA"
    "IkAARIAIkAARIAIkAARIAIkDg4AO6YwPH6Uu6AAAAAElFTkSuQmCC"
)


class MercadoPagoService:
    def __init__(self) -> None:
        self.access_token = os.getenv("MERCADOPAGO_ACCESS_TOKEN", "").strip()
        self.notification_url = os.getenv("MERCADOPAGO_NOTIFICATION_URL", "").strip()
        force_mock = os.getenv("MOCK_PAYMENTS", "false").lower() == "true"
        missing_token = not self.access_token or self.access_token.startswith("SEU_")
        self.mock_mode = force_mock or missing_token
        self.sdk = None

        if not self.mock_mode:
            import mercadopago

            self.sdk = mercadopago.SDK(self.access_token)

    def create_pix_payment(self, booking: Booking, user: User) -> dict[str, Any]:
        if self.mock_mode:
            copia_e_cola = (
                f"00020101021226840014br.gov.bcb.pix2562radclean.local/pix/booking-{booking.id}"
                "52040000530398654048.005802BR5925RAD CLEAN CONDOMINIO6009SAO PAULO62070503***6304ABCD"
            )
            return {
                "payment_id": f"mock-{booking.id}",
                "qr_code_base64": DEMO_QR_BASE64,
                "qr_code": copia_e_cola,
                "mock": True,
                "raw": {"message": "Pagamento simulado. Configure MERCADOPAGO_ACCESS_TOKEN para usar a API real."},
            }

        payment_data: dict[str, Any] = {
            "transaction_amount": float(booking.valor),
            "description": f"RadClean - Agendamento #{booking.id}",
            "payment_method_id": "pix",
            "external_reference": str(booking.id),
            "payer": {
                "email": user.email,
                "first_name": user.nome.split(" ")[0],
            },
        }

        if self.notification_url:
            payment_data["notification_url"] = self.notification_url

        response = self.sdk.payment().create(payment_data)  # type: ignore[union-attr]
        status_code = int(response.get("status", 500))
        body = response.get("response", {})

        if status_code not in (200, 201):
            message = body.get("message") or body.get("error") or "Falha ao criar pagamento PIX no Mercado Pago."
            raise RuntimeError(message)

        transaction_data = body.get("point_of_interaction", {}).get("transaction_data", {})
        return {
            "payment_id": str(body.get("id")),
            "qr_code_base64": transaction_data.get("qr_code_base64", ""),
            "qr_code": transaction_data.get("qr_code", ""),
            "mock": False,
            "raw": body,
        }

    def get_payment(self, payment_id: str) -> dict[str, Any] | None:
        if self.mock_mode or payment_id.startswith("mock-"):
            return None

        response = self.sdk.payment().get(payment_id)  # type: ignore[union-attr]
        status_code = int(response.get("status", 500))
        if status_code not in (200, 201):
            return None
        return response.get("response", {})
