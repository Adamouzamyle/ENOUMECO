# -*- coding: utf-8 -*-

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from services.api_client import APIClient, APIClientError


class StudentService:
    """Service client pour gérer les élèves."""

    ALLOWED_PHOTO_TYPES = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }

    def __init__(self, api_client: APIClient):
        self.api_client = api_client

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
    def _positive_id(
        value: Any,
        field_name: str,
    ) -> int:
        try:
            identifier = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"{field_name} doit être un entier."
            ) from exc

        if identifier <= 0:
            raise ValueError(
                f"{field_name} doit être supérieur à zéro."
            )

        return identifier

    @staticmethod
    def _form_value(value: Any) -> str:
        """
        Convertit une valeur en champ multipart.

        Une valeur None est envoyée comme chaîne vide afin de
        permettre au backend de traiter le champ Form/FormData.
        """

        if value is None:
            return ""

        if isinstance(value, bool):
            return "true" if value else "false"

        return str(value)

    @classmethod
    def _prepare_form_data(
        cls,
        student_data: Dict[str, Any],
    ) -> Dict[str, str]:
        return {
            key: cls._form_value(value)
            for key, value in student_data.items()
        }

    @classmethod
    def _open_photo(
        cls,
        photo_path: Optional[str],
    ) -> Tuple[
        Optional[Dict[str, Tuple[str, Any, str]]],
        Optional[Any],
    ]:
        """
        Ouvre une photo et retourne le paramètre `files` ainsi
        que le descripteur à fermer.

        Le fichier est fermé par le code appelant dans un bloc finally.
        """

        if not photo_path:
            return None, None

        photo_file = Path(photo_path)

        if not photo_file.is_file():
            raise FileNotFoundError(
                "La photo sélectionnée n'existe plus."
            )

        extension = photo_file.suffix.lower()

        if extension not in cls.ALLOWED_PHOTO_TYPES:
            allowed = ", ".join(
                sorted(cls.ALLOWED_PHOTO_TYPES.keys())
            )

            raise ValueError(
                "Format de photo non supporté. "
                f"Formats autorisés : {allowed}."
            )

        file_handle = photo_file.open("rb")

        files = {
            "photo": (
                photo_file.name,
                file_handle,
                cls.ALLOWED_PHOTO_TYPES[extension],
            )
        }

        return files, file_handle

    # ========================================================
    # CRÉER UN ÉLÈVE
    # ========================================================

    def create_student(
        self,
        student_data: Dict[str, Any],
        photo_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Crée un élève.

        L'endpoint reçoit un formulaire multipart, car il peut
        contenir simultanément des champs et une photo.
        """

        if not student_data:
            raise ValueError(
                "Les données de l'élève sont obligatoires."
            )

        data = self._prepare_form_data(
            student_data
        )

        files, file_handle = self._open_photo(
            photo_path
        )

        try:
            response_data = self.api_client.request(
                "POST",
                "/api/students",
                data=data,
                files=files,
            )
        finally:
            if file_handle is not None:
                file_handle.close()

        return self._ensure_dict(
            response_data,
            "de création de l'élève",
        )

    # ========================================================
    # MODIFIER UN ÉLÈVE
    # ========================================================

    def update_student(
        self,
        student_id: int,
        student_data: Dict[str, Any],
        photo_path: Optional[str] = None,
        remove_photo: bool = False,
    ) -> Dict[str, Any]:
        """
        Modifie un élève.

        `remove_photo` est envoyé sous forme textuelle, car les
        champs multipart sont des chaînes.
        """

        identifier = self._positive_id(
            student_id,
            "student_id",
        )

        data = self._prepare_form_data(
            student_data
        )

        data["remove_photo"] = (
            "true" if remove_photo else "false"
        )

        files, file_handle = self._open_photo(
            photo_path
        )

        try:
# [debug désactivé]             print("DEBUG update_student: PUT", identifier, "data =", data)
            response_data = self.api_client.request(
                "PUT",
                f"/api/students/{identifier}",
                data=data,
                files=files,
            )
        finally:
            if file_handle is not None:
                file_handle.close()

        return self._ensure_dict(
            response_data,
            "de modification de l'élève",
        )

    # ========================================================
    # LISTE DES ÉLÈVES
    # ========================================================

    def get_students_count(
        self,
        *,
        search: Optional[str] = None,
        classe_id: Optional[int] = None,
        classe_ids: Optional[str] = None,
    ) -> int:
        """Récupère le nombre total d'élèves (avec filtres)."""
        params = {}
        if search:
            params["search"] = str(search).strip()
        if classe_id is not None:
            params["classe_id"] = classe_id
        if classe_ids:
            params["classe_ids"] = classe_ids

        data = self.api_client.request(
            "GET",
            "/api/students/count",
            params=params,
        )

        if isinstance(data, dict):
            return int(data.get("total", 0))
        return 0

    def get_all_students(
        self,
        *,
        classe_id: Optional[int] = None,
        classe_ids: Optional[str] = None,
        school_year_id: Optional[int] = None,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Récupère les élèves avec filtres facultatifs."""

        params: Dict[str, Any] = {}

        if classe_id is not None:
            params["classe_id"] = self._positive_id(
                classe_id,
                "classe_id",
            )

        if school_year_id is not None:
            params["school_year_id"] = self._positive_id(
                school_year_id,
                "school_year_id",
            )

        if search:
            params["search"] = str(search).strip()

        params["page"] = page
        if classe_ids:
            params["classe_ids"] = classe_ids
        params["limit"] = limit

        data = self.api_client.request(
            "GET",
            "/api/students",
            params=params,
        )

        return self._ensure_list(
            data,
            "des élèves",
        )

    # ========================================================
    # UN ÉLÈVE
    # ========================================================

    def get_student(
        self,
        student_id: int,
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            student_id,
            "student_id",
        )

        data = self.api_client.request(
            "GET",
            f"/api/students/{identifier}",
        )

        return self._ensure_dict(
            data,
            "de l'élève",
        )

    # ========================================================
    # SUPPRIMER UN ÉLÈVE
    # ========================================================

    def delete_student(
        self,
        student_id: int,
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            student_id,
            "student_id",
        )

        data = self.api_client.request(
            "DELETE",
            f"/api/students/{identifier}",
        )

        if data is None:
            return {
                "message": (
                    "Élève supprimé avec succès."
                )
            }

        return self._ensure_dict(
            data,
            "de suppression de l'élève",
        )

    # ========================================================
    # PHOTO
    # ========================================================

    @classmethod
    def _get_mime_type(
        cls,
        extension: str,
    ) -> str:
        extension = extension.lower()

        if extension not in cls.ALLOWED_PHOTO_TYPES:
            raise ValueError(
                f"Extension photo non supportée : {extension}"
            )

        return cls.ALLOWED_PHOTO_TYPES[extension]


