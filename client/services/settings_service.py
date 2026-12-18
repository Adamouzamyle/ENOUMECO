# -*- coding: utf-8 -*-


from __future__ import annotations


from pprint import pformat
from typing import Any, Dict, List, Optional


from services.api_client import APIClient



class APIClientError(Exception):
    pass



class SettingsService:

    def get_ecolage_rules(self):
        return self.api_client.request(
            "GET", "/api/ecolage/rules"
        )

    def create_ecolage_rule(self, data):
        return self.api_client.request(
            "POST", "/api/ecolage/rules", json=data
        )

    def update_ecolage_rule(self, rule_id, data):
        return self.api_client.request(
            "PUT",
            f"/api/ecolage/rules/{rule_id}",
            json=data,
        )

    def delete_ecolage_rule(self, rule_id):
        return self.api_client.request(
            "DELETE", f"/api/ecolage/rules/{rule_id}"
        )
    """Service client pour le paramétrage de l'application."""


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


    def _get_list(
        self,
        endpoint: str,
        operation: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        data = self.api_client.request(
            "GET",
            endpoint,
            params=params or {},
        )


        return self._ensure_list(
            data,
            operation,
        )


    def _create(
        self,
        endpoint: str,
        payload: Dict[str, Any],
        operation: str,
    ) -> Dict[str, Any]:
        data = self.api_client.request(
            "POST",
            endpoint,
            json=payload,
        )


        return self._ensure_dict(
            data,
            operation,
        )


    def _update(
        self,
        endpoint: str,
        payload: Dict[str, Any],
        operation: str,
    ) -> Dict[str, Any]:
        data = self.api_client.request(
            "PUT",
            endpoint,
            json=payload,
        )


        return self._ensure_dict(
            data,
            operation,
        )


    def _delete(
        self,
        endpoint: str,
        operation: str,
    ) -> Dict[str, Any]:
        data = self.api_client.request(
            "DELETE",
            endpoint,
        )


        if data is None:
            return {
                "message": (
                    "Opération effectuée avec succès."
                )
            }


        return self._ensure_dict(
            data,
            operation,
        )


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
    def _clean_name(
        value: Any,
        field_name: str,
    ) -> str:
        name = str(value or "").strip()


        if not name:
            raise ValueError(
                f"{field_name} est obligatoire."
            )


        return name


    @staticmethod
    def _debug(
        title: str,
        data: Any = None,
    ) -> None:
        pass
        pass


        if data is not None:
            pass


        pass


    # ========================================================
    # CATÉGORIES DE CLASSES
    # ========================================================


    def get_class_categories(
        self,
    ) -> List[Dict[str, Any]]:
        return self._get_list(
            "/api/class-categories",
            "des catégories de classes",
        )


    def create_class_category(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = dict(data)


        if "nom" in payload:
            payload["nom"] = self._clean_name(
                payload["nom"],
                "Le nom de la catégorie",
            )


        return self._create(
            "/api/class-categories",
            payload,
            "de création de la catégorie de classe",
        )


    # ========================================================
    # CLASSES
    # ========================================================


    def get_classes_settings(
        self,
    ) -> List[Dict[str, Any]]:
        return self._get_list(
            "/api/classes-settings",
            "des classes",
        )


    def create_class(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        category_id = data.get("category_id")


        if category_id is None:
            raise ValueError(
                "La catégorie de la classe est obligatoire."
            )


        payload = {
            "nom": self._clean_name(
                data.get("nom"),
                "Le nom de la classe",
            ),
            "niveau": data.get("niveau"),
            "ordre": int(data.get("ordre", 0)),
            "is_active": bool(
                data.get("is_active", True)
            ),
            "category_id": self._positive_id(
                category_id,
                "category_id",
            ),
        }


        if payload["ordre"] < 0:
            raise ValueError(
                "L'ordre ne peut pas être négatif."
            )


        return self._create(
            "/api/classes-settings",
            payload,
            "de création de la classe",
        )


    def update_class(
        self,
        class_id: int,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            class_id,
            "class_id",
        )


        payload: Dict[str, Any] = {}


        if "nom" in data and data["nom"] is not None:
            payload["nom"] = self._clean_name(
                data["nom"],
                "Le nom de la classe",
            )


        if "niveau" in data:
            niveau = data["niveau"]
            if niveau is None:
                payload["niveau"] = None
            else:
                niveau_str = str(niveau).strip()
                payload["niveau"] = niveau_str if niveau_str else None


        if "ordre" in data and data["ordre"] is not None:
            ordre = int(data["ordre"])


            if ordre < 0:
                raise ValueError(
                    "L'ordre ne peut pas être négatif."
                )


            payload["ordre"] = ordre


        if "is_active" in data:
            payload["is_active"] = bool(
                data["is_active"]
            )


        if "category_id" in data:
            payload["category_id"] = self._positive_id(
                data["category_id"],
                "category_id",
            )


        if not payload:
            raise ValueError(
                "Aucune donnée à modifier."
            )


        return self._update(
            f"/api/classes-settings/{identifier}",
            payload,
            "de modification de la classe",
        )


    def delete_class(
        self,
        class_id: int,
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            class_id,
            "class_id",
        )


        return self._delete(
            f"/api/classes-settings/{identifier}",
            "de suppression de la classe",
        )


    # ========================================================
    # ANNÉES SCOLAIRES
    # ========================================================


    def get_school_years_settings(
        self,
    ) -> List[Dict[str, Any]]:
        return self._get_list(
            "/api/school-years/all",
            "des années scolaires",
        )


    def create_school_year(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = dict(data)


        if "label" in payload:
            payload["label"] = self._clean_name(
                payload["label"],
                "Le libellé de l'année scolaire",
            )


        return self._create(
            "/api/school-years",
            payload,
            "de création de l'année scolaire",
        )


    def update_school_year(
        self,
        year_id: int,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            year_id,
            "year_id",
        )


        if not data:
            raise ValueError(
                "Aucune donnée à modifier."
            )


        return self._update(
            f"/api/school-years/{identifier}",
            dict(data),
            "de modification de l'année scolaire",
        )


    def delete_school_year(
        self,
        year_id: int,
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            year_id,
            "year_id",
        )


        return self._delete(
            f"/api/school-years/{identifier}",
            "de suppression de l'année scolaire",
        )


    # ========================================================
    # CATÉGORIES DE DISCIPLINES
    # ========================================================


    def get_subject_categories(
        self,
    ) -> List[Dict[str, Any]]:
        return self._get_list(
            "/api/subject-categories",
            "des catégories de disciplines",
        )


    def create_subject_category(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = dict(data)


        if "nom" in payload:
            payload["nom"] = self._clean_name(
                payload["nom"],
                "Le nom de la catégorie",
            )


        return self._create(
            "/api/subject-categories",
            payload,
            "de création de la catégorie de discipline",
        )


    # ========================================================
    # DISCIPLINES (MATIÈRES)
    # ========================================================


    def get_subjects_settings(
        self,
    ) -> List[Dict[str, Any]]:
        return self._get_list(
            "/api/subjects/all",
            "des disciplines",
        )


    def create_subject(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        self._debug(
            "Création matière - données reçues du formulaire",
            data,
        )

        payload = {
            "nom": self._clean_name(
                data.get("nom"),
                "Le nom de la discipline",
            ),
            "ordre": int(data.get("ordre", 0)),
            "is_active": bool(
                data.get("is_active", True)
            ),
        }

        if payload["ordre"] < 0:
            raise ValueError(
                "L'ordre ne peut pas être négatif."
            )

        if data.get("description") is not None:
            payload["description"] = str(
                data["description"]
            ).strip() or None

        if data.get("category_id") is not None:
            payload["category_id"] = self._positive_id(
                data["category_id"],
                "category_id",
            )

        self._debug(
            "Création matière - payload POST /api/subjects",
            payload,
        )

        subject_result = self._create(
            "/api/subjects",
            payload,
            "de création de la discipline",
        )

        self._debug(
            "Création matière - réponse POST /api/subjects",
            subject_result,
        )

        classes_affectees = data.get("classes_affectees") or []
        coefficient = data.get("coefficient")

        for class_id in classes_affectees:
            class_subject_payload = {
                "classe_id": self._positive_id(
                    class_id,
                    "classes_affectees",
                ),
                "subject_id": subject_result["id"],
                "coefficient": (
                    float(coefficient)
                    if coefficient is not None
                    else 1.0
                ),
                "ordre": int(data.get("ordre", 0)),
                "is_active": bool(
                    data.get("is_active", True)
                ),
            }

            self._debug(
                "Création matière - payload POST /api/class-subjects",
                class_subject_payload,
            )

            self._create(
                "/api/class-subjects",
                class_subject_payload,
                "de création de l'association discipline-classe",
            )

        return subject_result

    def update_subject(
        self,
        subject_id: int,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            subject_id,
            "subject_id",
        )

        self._debug(
            "Modification matière - données reçues du formulaire",
            {
                "subject_id": identifier,
                "data": data,
            },
        )

        payload: Dict[str, Any] = {}

        if "nom" in data and data["nom"] is not None:
            payload["nom"] = self._clean_name(
                data["nom"],
                "Le nom de la discipline",
            )

        if "description" in data:
            payload["description"] = (
                None
                if data["description"] is None
                else str(data["description"]).strip()
            )

        if "ordre" in data and data["ordre"] is not None:
            ordre = int(data["ordre"])

            if ordre < 0:
                raise ValueError(
                    "L'ordre ne peut pas être négatif."
                )

            payload["ordre"] = ordre

        if "is_active" in data:
            payload["is_active"] = bool(data["is_active"])

        if "category_id" in data:
            payload["category_id"] = self._positive_id(
                data["category_id"],
                "category_id",
            )

        if payload:
            subject_result = self._update(
                f"/api/subjects/{identifier}",
                payload,
                "de modification de la discipline",
            )
        else:
            subject_result = {
                "id": identifier,
            }

        classes_affectees = data.get("classes_affectees")
        coefficient = data.get("coefficient")

        if classes_affectees is None:
            self._debug(
                "Modification matière - association non demandée",
            )
            return subject_result

        selected_class_ids = {
            self._positive_id(class_id, "classes_affectees")
            for class_id in classes_affectees
        }

        subjects = self.get_subjects_settings()

        existing_associations = []

        for subject in subjects:
            if str(subject.get("id")) != str(identifier):
                continue

            associations = (
                subject.get("classes")
                or subject.get("classes_data")
                or []
            )

            for assoc in associations:
                association_id = assoc.get("class_subject_id")
                if association_id is None:
                    continue
                class_id = (
                    assoc.get("class_id")
                    or assoc.get("classe_id")
                )
                if class_id is None:
                    continue
                existing_associations.append(
                    {
                        "association_id": int(association_id),
                        "classe_id": int(class_id),
                    }
                )

        existing_class_ids = {
            association["classe_id"]
            for association in existing_associations
        }

        coefficient_value = (
            float(coefficient)
            if coefficient is not None
            else 1.0
        )

        for association in existing_associations:
            if association["classe_id"] in selected_class_ids:
                continue

            self._delete(
                f"/api/class-subjects/{association['association_id']}",
                "de suppression de l'association discipline-classe",
            )

        for association in existing_associations:
            if association["classe_id"] not in selected_class_ids:
                continue

            self._update(
                f"/api/class-subjects/{association['association_id']}",
                {
                    "coefficient": coefficient_value,
                    "ordre": int(data.get("ordre", 0)),
                    "is_active": bool(
                        data.get("is_active", True)
                    ),
                },
                "de mise à jour de l'association discipline-classe",
            )

        for class_id in sorted(
            selected_class_ids - existing_class_ids
        ):
            self._create(
                "/api/class-subjects",
                {
                    "classe_id": class_id,
                    "subject_id": identifier,
                    "coefficient": coefficient_value,
                    "ordre": int(data.get("ordre", 0)),
                    "is_active": bool(
                        data.get("is_active", True)
                    ),
                },
                "de création de l'association discipline-classe",
            )

        return subject_result
    def delete_subject(
        self,
        subject_id: int,
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            subject_id,
            "subject_id",
        )


        return self._delete(
            f"/api/subjects/{identifier}",
            "de suppression de la discipline",
        )


    # ========================================================
    # DISCIPLINES PAR CLASSE
    # ========================================================


    def get_subjects_by_class(
        self,
        class_id: int,
    ) -> List[Dict[str, Any]]:
        identifier = self._positive_id(
            class_id,
            "class_id",
        )


        return self._get_list(
            f"/api/classes/{identifier}/subjects",
            "des disciplines de la classe",
        )


    def create_class_subject(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        if data.get("classe_id") is None:
            raise ValueError(
                "classe_id est obligatoire."
            )


        if data.get("subject_id") is None:
            raise ValueError(
                "subject_id est obligatoire."
            )


        coefficient = float(
            data.get("coefficient", 1.0)
        )


        ordre = int(data.get("ordre", 0))


        if coefficient <= 0:
            raise ValueError(
                "Le coefficient doit être positif."
            )


        if ordre < 0:
            raise ValueError(
                "L'ordre ne peut pas être négatif."
            )


        payload = {
            "classe_id": self._positive_id(
                data["classe_id"],
                "classe_id",
            ),
            "subject_id": self._positive_id(
                data["subject_id"],
                "subject_id",
            ),
            "ordre": ordre,
            "coefficient": coefficient,
            "is_active": bool(
                data.get("is_active", True)
            ),
        }


        return self._create(
            "/api/class-subjects",
            payload,
            "de l'association discipline-classe",
        )


    def update_class_subject(
        self,
        association_id: int,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            association_id,
            "association_id",
        )


        payload: Dict[str, Any] = {}


        if "classe_id" in data:
            payload["classe_id"] = self._positive_id(
                data["classe_id"],
                "classe_id",
            )


        if "coefficient" in data:
            coefficient = float(
                data["coefficient"]
            )


            if coefficient <= 0:
                raise ValueError(
                    "Le coefficient doit être positif."
                )


            payload["coefficient"] = coefficient


        if "ordre" in data:
            ordre = int(data["ordre"])


            if ordre < 0:
                raise ValueError(
                    "L'ordre ne peut pas être négatif."
                )


            payload["ordre"] = ordre


        if "is_active" in data:
            payload["is_active"] = bool(
                data["is_active"]
            )


        if not payload:
            raise ValueError(
                "Aucune donnée à modifier."
            )


        return self._update(
            f"/api/class-subjects/{identifier}",
            payload,
            "de modification de l'association",
        )


    def delete_class_subject(
        self,
        association_id: int,
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            association_id,
            "association_id",
        )


        return self._delete(
            f"/api/class-subjects/{identifier}",
            "de retrait de la discipline de la classe",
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
            params["class_id"] = self._positive_id(
                classe_id,
                "classe_id",
            )


        return self._get_list(
            "/api/class-evaluation-rules",
            "des règles d'évaluation",
            params=params,
        )


    def create_class_evaluation_rule(
        self,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        if data.get("classe_id") is None:
            raise ValueError(
                "classe_id est obligatoire."
            )


        appreciation = self._clean_name(
            data.get("appreciation"),
            "L'appréciation",
        )


        code = data.get("code")
        note_min = data.get("note_min")
        note_max = data.get("note_max")


        if code:
            code = str(code).strip().upper()


            if note_min is not None or note_max is not None:
                raise ValueError(
                    "Une règle ne peut pas contenir "
                    "un code et une plage numérique."
                )


            note_min = None
            note_max = None
        else:
            if note_min is None or note_max is None:
                raise ValueError(
                    "La règle doit contenir un code "
                    "ou une plage numérique complète."
                )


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


        payload = {
            "classe_id": self._positive_id(
                data["classe_id"],
                "classe_id",
            ),
            "code": code,
            "note_min": note_min,
            "note_max": note_max,
            "appreciation": appreciation,
            "ordre": int(data.get("ordre", 0)),
            "is_active": bool(
                data.get("is_active", True)
            ),
        }


        if payload["ordre"] < 0:
            raise ValueError(
                "L'ordre ne peut pas être négatif."
            )


        return self._create(
            "/api/class-evaluation-rules",
            payload,
            "de création de la règle d'évaluation",
        )


    def update_class_evaluation_rule(
        self,
        rule_id: int,
        data: Dict[str, Any],
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            rule_id,
            "rule_id",
        )


        payload = dict(data)


        if "classe_id" in payload:
            payload["classe_id"] = self._positive_id(
                payload["classe_id"],
                "classe_id",
            )


        if "code" in payload and payload["code"]:
            payload["code"] = str(
                payload["code"]
            ).strip().upper()


        if "appreciation" in payload:
            payload["appreciation"] = self._clean_name(
                payload["appreciation"],
                "L'appréciation",
            )


        if "note_min" in payload:
            payload["note_min"] = (
                None
                if payload["note_min"] is None
                else float(payload["note_min"])
            )


        if "note_max" in payload:
            payload["note_max"] = (
                None
                if payload["note_max"] is None
                else float(payload["note_max"])
            )


        if not payload:
            raise ValueError(
                "Aucune donnée à modifier."
            )


        return self._update(
            f"/api/class-evaluation-rules/{identifier}",
            payload,
            "de modification de la règle d'évaluation",
        )


    def delete_class_evaluation_rule(
        self,
        rule_id: int,
    ) -> Dict[str, Any]:
        identifier = self._positive_id(
            rule_id,
            "rule_id",
        )


        return self._delete(
            f"/api/class-evaluation-rules/{identifier}",
            "de suppression de la règle d'évaluation",
        )


    def get_evaluation_settings(
        self,
    ) -> List[Dict[str, Any]]:
        """Alias utilisé par l'administration."""


        return self.get_class_evaluation_rules()

    def get_student_payments(
        self, student_id=None, school_year_id=None,
        mois=None,
    ):
        params = {}
        if student_id is not None:
            params["student_id"] = int(student_id)
        if school_year_id is not None:
            params["school_year_id"] = int(school_year_id)
        if mois is not None:
            params["mois"] = mois
        return self.api_client.request(
            "GET", "/api/student-payments", params=params
        )

    def save_student_payments(self, data):
        return self.api_client.request(
            "POST", "/api/student-payments", json=data
        )

    def delete_student_payment(
        self, student_id, school_year_id, mois
    ):
        return self.api_client.request(
            "DELETE",
            "/api/student-payments",
            params={
                "student_id": int(student_id),
                "school_year_id": int(school_year_id),
                "mois": mois,
            },
        )



