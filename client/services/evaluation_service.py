# -*- coding: utf-8 -*-

from __future__ import annotations

from typing import Any, Dict, List, Optional

from services.api_client import APIClient, APIClientError


class EvaluationService:
    """
    Service client pour :

    - les évaluations des élèves ;
    - les bulletins ;
    - les matières et associations classe-matière ;
    - les classes ;
    - les années scolaires ;
    - les règles d'évaluation par classe.
    """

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

    # ========================================================
    # ÉVALUATIONS DES ÉLÈVES
    # ========================================================

    def get_evaluations(
        self,
        student_id: Optional[int] = None,
        classe_id: Optional[int] = None,
        subject_id: Optional[int] = None,
        school_year_id: Optional[int] = None,
        bimestre: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {}

        if student_id is not None:
            params["student_id"] = int(student_id)

        if classe_id is not None:
            params["classe_id"] = int(classe_id)

        if subject_id is not None:
            params["subject_id"] = int(subject_id)

        if school_year_id is not None:
            params["school_year_id"] = int(
                school_year_id
            )

        if bimestre is not None:
            params["bimestre"] = int(bimestre)

        data = self.api_client.request(
            "GET",
            "/api/student-evaluations",
            params=params,
        )

        return self._ensure_list(
            data,
            "des évaluations",
        )

    def create_evaluation(
        self,
        evaluation_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = dict(evaluation_data)

        self._validate_evaluation_payload(payload)

        data = self.api_client.request(
            "POST",
            "/api/student-evaluations",
            json=payload,
        )

        return self._ensure_dict(
            data,
            "de création de l'évaluation",
        )

    def update_evaluation(
        self,
        evaluation_id: int,
        evaluation_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        if evaluation_id <= 0:
            raise ValueError(
                "evaluation_id doit être supérieur à zéro."
            )

        payload = dict(evaluation_data)

        self._validate_partial_evaluation_payload(
            payload
        )

        data = self.api_client.request(
            "PUT",
            f"/api/student-evaluations/{int(evaluation_id)}",
            json=payload,
        )

        return self._ensure_dict(
            data,
            "de modification de l'évaluation",
        )

    def delete_evaluation(
        self,
        evaluation_id: int,
    ) -> Dict[str, Any]:
        if evaluation_id <= 0:
            raise ValueError(
                "evaluation_id doit être supérieur à zéro."
            )

        data = self.api_client.request(
            "DELETE",
            f"/api/student-evaluations/{int(evaluation_id)}",
        )

        if data is None:
            return {
                "message": (
                    "Évaluation désactivée avec succès."
                )
            }

        return self._ensure_dict(
            data,
            "de suppression de l'évaluation",
        )

    @staticmethod
    def _validate_evaluation_payload(
        payload: Dict[str, Any],
    ) -> None:
        value = payload.get("value")
        code = payload.get("code")

        has_value = value is not None
        has_code = bool(
            isinstance(code, str)
            and code.strip()
        )

        if has_value == has_code:
            raise ValueError(
                "Une évaluation doit contenir soit "
                "value, soit code, mais pas les deux."
            )

        if has_value:
            numeric_value = float(value)

            if not 0 <= numeric_value <= 20:
                raise ValueError(
                    "value doit être compris entre 0 et 20."
                )

            payload["value"] = numeric_value
            payload["code"] = None

        if has_code:
            payload["code"] = code.strip().upper()
            payload["value"] = None

        bimestre = payload.get("bimestre")

        if bimestre is not None:
            bimestre = int(bimestre)

            if not 1 <= bimestre <= 5:
                raise ValueError(
                    "bimestre doit être compris entre 1 et 5."
                )

            payload["bimestre"] = bimestre

    @staticmethod
    def _validate_partial_evaluation_payload(
        payload: Dict[str, Any],
    ) -> None:
        if "value" in payload and payload["value"] is not None:
            value = float(payload["value"])

            if not 0 <= value <= 20:
                raise ValueError(
                    "value doit être compris entre 0 et 20."
                )

            payload["value"] = value
            payload["code"] = None

        elif "code" in payload and payload["code"] is not None:
            code = str(payload["code"]).strip()

            if not code:
                raise ValueError(
                    "code ne peut pas être vide."
                )

            payload["code"] = code.upper()
            payload["value"] = None

        if "bimestre" in payload:
            bimestre = payload["bimestre"]

            if bimestre is not None:
                bimestre = int(bimestre)

                if not 1 <= bimestre <= 5:
                    raise ValueError(
                        "bimestre doit être compris entre 1 et 5."
                    )

                payload["bimestre"] = bimestre

    # ========================================================
    # BULLETIN
    # ========================================================

    def get_bulletin(
        self,
        student_id: int,
        school_year_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        if student_id <= 0:
            raise ValueError(
                "student_id doit être supérieur à zéro."
            )

        params: Dict[str, Any] = {}

        if school_year_id is not None:
            params["school_year_id"] = int(
                school_year_id
            )

        data = self.api_client.request(
            "GET",
            f"/api/students/{int(student_id)}/bulletin",
            params=params,
        )

        return self._ensure_dict(
            data,
            "du bulletin",
        )

    # ========================================================
    # CLASSES
    # ========================================================

    def get_classes(self) -> List[Dict[str, Any]]:
        data = self.api_client.request(
            "GET",
            "/api/classes-settings",
        )

        return self._ensure_list(
            data,
            "des classes",
        )

    # ========================================================
    # MATIÈRES
    # ========================================================

    def get_subjects(self) -> List[Dict[str, Any]]:
        data = self.api_client.request(
            "GET",
            "/api/subjects/all",
        )

        return self._ensure_list(
            data,
            "des disciplines",
        )

    def get_active_subjects(
        self,
    ) -> List[Dict[str, Any]]:
        data = self.api_client.request(
            "GET",
            "/api/subjects",
        )

        return self._ensure_list(
            data,
            "des disciplines actives",
        )

    def get_subjects_by_class(
        self,
        classe_id: int,
    ) -> List[Dict[str, Any]]:
        if classe_id <= 0:
            raise ValueError(
                "classe_id doit être supérieur à zéro."
            )

        data = self.api_client.request(
            "GET",
            f"/api/classes/{int(classe_id)}/subjects",
        )

        return self._ensure_list(
            data,
            "des disciplines de la classe",
        )

    def add_subject_to_class(
        self,
        classe_id: int,
        subject_id: int,
        coefficient: float = 1.0,
        ordre: int = 0,
    ) -> Dict[str, Any]:
        if classe_id <= 0 or subject_id <= 0:
            raise ValueError(
                "Les identifiants doivent être positifs."
            )

        if coefficient <= 0:
            raise ValueError(
                "Le coefficient doit être supérieur à zéro."
            )

        if ordre < 0:
            raise ValueError(
                "L'ordre ne peut pas être négatif."
            )

        payload = {
            "classe_id": int(classe_id),
            "subject_id": int(subject_id),
            "coefficient": float(coefficient),
            "ordre": int(ordre),
            "is_active": True,
        }

        data = self.api_client.request(
            "POST",
            "/api/class-subjects",
            json=payload,
        )

        return self._ensure_dict(
            data,
            "de l'association classe-matière",
        )

    def update_class_subject(
        self,
        association_id: int,
        *,
        coefficient: Optional[float] = None,
        ordre: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Dict[str, Any]:
        if association_id <= 0:
            raise ValueError(
                "association_id doit être positif."
            )

        payload: Dict[str, Any] = {}

        if coefficient is not None:
            if coefficient <= 0:
                raise ValueError(
                    "Le coefficient doit être positif."
                )

            payload["coefficient"] = float(
                coefficient
            )

        if ordre is not None:
            if ordre < 0:
                raise ValueError(
                    "L'ordre ne peut pas être négatif."
                )

            payload["ordre"] = int(ordre)

        if is_active is not None:
            payload["is_active"] = bool(
                is_active
            )

        data = self.api_client.request(
            "PUT",
            f"/api/class-subjects/{int(association_id)}",
            json=payload,
        )

        return self._ensure_dict(
            data,
            "de modification de l'association",
        )

    def remove_subject_from_class(
        self,
        association_id: int,
    ) -> Dict[str, Any]:
        if association_id <= 0:
            raise ValueError(
                "association_id doit être positif."
            )

        data = self.api_client.request(
            "DELETE",
            f"/api/class-subjects/{int(association_id)}",
        )

        if data is None:
            return {
                "message": (
                    "Discipline retirée avec succès."
                )
            }

        return self._ensure_dict(
            data,
            "de retrait de la discipline",
        )

    # ========================================================
    # ÉLÈVES D'UNE CLASSE
    # ========================================================

    def get_students_by_class(
        self,
        classe_id: int,
    ) -> List[Dict[str, Any]]:
        if classe_id <= 0:
            raise ValueError(
                "classe_id doit être positif."
            )

        data = self.api_client.request(
            "GET",
            "/api/students",
        )

        students = self._ensure_list(
            data,
            "des élèves",
        )

        return [
            student
            for student in students
            if student.get("classe_id")
            == int(classe_id)
        ]

    # ========================================================
    # ANNÉES SCOLAIRES
    # ========================================================

    def get_school_years(
        self,
    ) -> List[Dict[str, Any]]:
        data = self.api_client.request(
            "GET",
            "/api/school-years/all",
        )

        return self._ensure_list(
            data,
            "des années scolaires",
        )

    # ========================================================
    # RÈGLES D'ÉVALUATION PAR CLASSE
    # ========================================================

    def get_class_evaluation_rules(
        self,
        classe_id: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {}

        if classe_id is not None:
            if classe_id <= 0:
                raise ValueError(
                    "classe_id doit être positif."
                )

            params["class_id"] = int(classe_id)

        data = self.api_client.request(
            "GET",
            "/api/class-evaluation-rules",
            params=params,
        )

        return self._ensure_list(
            data,
            "des règles d'évaluation",
        )

    def create_class_evaluation_rule(
        self,
        rule_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = dict(rule_data)

        if "classe_id" not in payload:
            raise ValueError(
                "Le champ classe_id est obligatoire."
            )

        payload["classe_id"] = int(
            payload["classe_id"]
        )

        self._validate_rule_payload(payload)

        data = self.api_client.request(
            "POST",
            "/api/class-evaluation-rules",
            json=payload,
        )

        return self._ensure_dict(
            data,
            "de création de la règle",
        )

    def update_class_evaluation_rule(
        self,
        rule_id: int,
        rule_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        if rule_id <= 0:
            raise ValueError(
                "rule_id doit être positif."
            )

        payload = dict(rule_data)

        if "classe_id" in payload:
            payload["classe_id"] = int(
                payload["classe_id"]
            )

        if "code" in payload and payload["code"]:
            payload["code"] = str(
                payload["code"]
            ).strip().upper()

        if "appreciation" in payload:
            payload["appreciation"] = str(
                payload["appreciation"]
            ).strip()

        data = self.api_client.request(
            "PUT",
            f"/api/class-evaluation-rules/{int(rule_id)}",
            json=payload,
        )

        return self._ensure_dict(
            data,
            "de modification de la règle",
        )

    def delete_class_evaluation_rule(
        self,
        rule_id: int,
    ) -> Dict[str, Any]:
        if rule_id <= 0:
            raise ValueError(
                "rule_id doit être positif."
            )

        data = self.api_client.request(
            "DELETE",
            f"/api/class-evaluation-rules/{int(rule_id)}",
        )

        if data is None:
            return {
                "message": (
                    "Règle désactivée avec succès."
                )
            }

        return self._ensure_dict(
            data,
            "de suppression de la règle",
        )

    def get_evaluation_settings(
        self,
    ) -> List[Dict[str, Any]]:
        """
        Retourne les règles par classe.

        L'ancien endpoint /api/evaluation-settings
        était basé sur les anciennes tables.
        """

        return self.get_class_evaluation_rules()

    @staticmethod
    def _validate_rule_payload(
        payload: Dict[str, Any],
    ) -> None:
        code = payload.get("code")
        note_min = payload.get("note_min")
        note_max = payload.get("note_max")

        has_code = bool(
            isinstance(code, str)
            and code.strip()
        )

        has_min = note_min is not None
        has_max = note_max is not None

        if has_code and (has_min or has_max):
            raise ValueError(
                "Une règle ne peut pas contenir "
                "un code et une plage numérique."
            )

        if not has_code and not (has_min and has_max):
            raise ValueError(
                "Une règle doit contenir un code "
                "ou une plage numérique complète."
            )

        if has_min and has_max:
            note_min = float(note_min)
            note_max = float(note_max)

            if not 0 <= note_min <= 20:
                raise ValueError(
                    "note_min doit être compris entre 0 et 20."
                )

            if not 0 <= note_max <= 20:
                raise ValueError(
                    "note_max doit être compris entre 0 et 20."
                )

            if note_min > note_max:
                raise ValueError(
                    "note_min ne peut pas dépasser note_max."
                )

            payload["note_min"] = note_min
            payload["note_max"] = note_max

        if has_code:
            payload["code"] = code.strip().upper()
            payload["note_min"] = None
            payload["note_max"] = None


