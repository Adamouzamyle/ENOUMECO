# -*- coding: utf-8 -*-

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from services.api_client import APIClient, APIClientError


class PaymentService:
    """Service client pour gérer les paiements."""

    ALLOWED_PAYMENT_METHODS = {
        "Espèces",
        "Virement",
        "Chèque",
        "Autre",
    }

    def __init__(self, api_client: APIClient):
        self.api_client = api_client

    @staticmethod
    def _ensure_list(
        data: Any,
        resource_name: str,
    ) -> List[Dict[str, Any]]:
        if not isinstance(data, list):
            raise APIClientError(
                f"La réponse {resource_name} doit être une liste."
            )

        return data

    @staticmethod
    def _ensure_dict(
        data: Any,
        resource_name: str,
    ) -> Dict[str, Any]:
        if not isinstance(data, dict):
            raise APIClientError(
                f"La réponse {resource_name} doit être un objet."
            )

        return data

    @staticmethod
    def _normalize_amount(
        amount: Any,
    ) -> str:
        """
        Convertit le montant en chaîne décimale.

        La chaîne est préférable à un float pour éviter les
        erreurs d'arrondi lors du traitement des montants.
        """

        if amount is None:
            raise ValueError(
                "Le montant est obligatoire."
            )

        try:
            decimal_amount = Decimal(str(amount))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(
                "Le montant doit être numérique."
            ) from exc

        if decimal_amount <= 0:
            raise ValueError(
                "Le montant doit être supérieur à zéro."
            )

        if decimal_amount.as_tuple().exponent < -2:
            raise ValueError(
                "Le montant ne peut pas comporter plus de "
                "deux décimales."
            )

        return format(decimal_amount, "f")

    @classmethod
    def _validate_payment_payload(
        cls,
        payment_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = dict(payment_data)

        if "student_id" not in payload:
            raise ValueError(
                "Le champ student_id est obligatoire."
            )

        student_id = int(payload["student_id"])

        if student_id <= 0:
            raise ValueError(
                "student_id doit être supérieur à zéro."
            )

        payload["student_id"] = student_id

        if "amount" not in payload:
            raise ValueError(
                "Le champ amount est obligatoire."
            )

        payload["amount"] = cls._normalize_amount(
            payload["amount"]
        )

        payment_method = payload.get(
            "payment_method",
            payload.get("mode_paiement"),
        )

        if not payment_method:
            raise ValueError(
                "Le mode de paiement est obligatoire."
            )

        payment_method = str(
            payment_method
        ).strip()

        if payment_method not in cls.ALLOWED_PAYMENT_METHODS:
            allowed = ", ".join(
                sorted(cls.ALLOWED_PAYMENT_METHODS)
            )

            raise ValueError(
                "Mode de paiement invalide. "
                f"Valeurs autorisées : {allowed}."
            )

        payload["payment_method"] = payment_method

        if "reference" in payload:
            reference = payload["reference"]

            if reference is not None:
                payload["reference"] = str(
                    reference
                ).strip() or None

        if "description" in payload:
            description = payload["description"]

            if description is not None:
                payload["description"] = str(
                    description
                ).strip() or None

        return payload

    # ========================================================
    # PAIEMENTS
    # ========================================================

    def create_payment(
        self,
        payment_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Crée un nouveau paiement."""

        payload = self._validate_payment_payload(
            payment_data
        )

        data = self.api_client.request(
            "POST",
            "/api/payments",
            json=payload,
        )

        return self._ensure_dict(
            data,
            "de création du paiement",
        )

    def get_all_payments(
        self,
        *,
        student_id: Optional[int] = None,
        school_year_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Récupère les paiements, avec filtres facultatifs."""

        params: Dict[str, Any] = {}

        if student_id is not None:
            if student_id <= 0:
                raise ValueError(
                    "student_id doit être positif."
                )

            params["student_id"] = int(student_id)

        if school_year_id is not None:
            if school_year_id <= 0:
                raise ValueError(
                    "school_year_id doit être positif."
                )

            params["school_year_id"] = int(
                school_year_id
            )

        data = self.api_client.request(
            "GET",
            "/api/payments",
            params=params,
        )

        return self._ensure_list(
            data,
            "des paiements",
        )

    def get_student_payments(
        self,
        student_id: int,
    ) -> List[Dict[str, Any]]:
        """Récupère les paiements d'un élève."""

        if student_id <= 0:
            raise ValueError(
                "student_id doit être supérieur à zéro."
            )

        data = self.api_client.request(
            "GET",
            f"/api/students/{int(student_id)}/payments",
        )

        return self._ensure_list(
            data,
            "des paiements de l'élève",
        )

    def get_payment(
        self,
        payment_id: int,
    ) -> Dict[str, Any]:
        """Récupère un paiement par son identifiant."""

        if payment_id <= 0:
            raise ValueError(
                "payment_id doit être positif."
            )

        data = self.api_client.request(
            "GET",
            f"/api/payments/{int(payment_id)}",
        )

        return self._ensure_dict(
            data,
            "du paiement",
        )

    def update_payment(
        self,
        payment_id: int,
        payment_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Modifie un paiement existant."""

        if payment_id <= 0:
            raise ValueError(
                "payment_id doit être positif."
            )

        payload = self._validate_payment_payload(
            payment_data
        )

        data = self.api_client.request(
            "PUT",
            f"/api/payments/{int(payment_id)}",
            json=payload,
        )

        return self._ensure_dict(
            data,
            "de modification du paiement",
        )

    def delete_payment(
        self,
        payment_id: int,
    ) -> Dict[str, Any]:
        """Supprime ou désactive un paiement."""

        if payment_id <= 0:
            raise ValueError(
                "payment_id doit être positif."
            )

        data = self.api_client.request(
            "DELETE",
            f"/api/payments/{int(payment_id)}",
        )

        if data is None:
            return {
                "message": (
                    "Paiement supprimé avec succès."
                )
            }

        return self._ensure_dict(
            data,
            "de suppression du paiement",
        )

    # ========================================================
    # ÉLÈVES
    # ========================================================

    def get_all_students(
        self,
    ) -> List[Dict[str, Any]]:
        """Récupère tous les élèves."""

        data = self.api_client.request(
            "GET",
            "/api/students",
        )

        return self._ensure_list(
            data,
            "des élèves",
        )


