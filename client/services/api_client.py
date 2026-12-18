from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import httpx


def _url_serveur_par_defaut() -> str:
    """Lit l'URL du serveur dans config.json (a cote de l'exe)."""
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent.parent
    fichier = base / "config.json"
    try:
        donnees = json.loads(
            fichier.read_text(
                encoding="utf-8"
            )
        )
        url = donnees.get(
            "serveur_url"
        )
        if url:
            return str(url)
    except Exception:
        pass
    return "http://SERVEURENOUMECO:8000"


class APIClientError(Exception):
    """Erreur générale du client API."""

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        payload: Any = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class APIClient:
    """Client HTTP synchrone pour l'API ENOUMECO."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: float = 10.0,
    ):
        if base_url is None:
            base_url = (
                _url_serveur_par_defaut()
            )
        self.base_url = base_url.rstrip("/")
        self.token: Optional[str] = None

        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout),
            headers={
                "Accept": "application/json",
            },
        )

    @property
    def is_authenticated(self) -> bool:
        """Indique si un token est actuellement chargé."""

        return bool(self.token)

    def _headers(
        self,
        authenticated: bool = True,
    ) -> Dict[str, str]:
        """Construit les en-têtes HTTP."""

        headers: Dict[str, str] = {
            "Accept": "application/json",
        }

        if authenticated:
            if not self.token:
                raise APIClientError(
                    "Utilisateur non connecté."
                )

            headers["Authorization"] = (
                f"Bearer {self.token}"
            )

        return headers

    @staticmethod
    def _error_message(response: httpx.Response) -> str:
        """Extrait un message d'erreur lisible depuis la réponse."""

        try:
            payload = response.json()

            if isinstance(payload, dict):
                detail = payload.get("detail")

                if detail:
                    return str(detail)

            return str(payload)

        except ValueError:
            return response.text or "Erreur HTTP inconnue."

    def _handle_response(
        self,
        response: httpx.Response,
    ) -> Any:
        """
        Vérifie la réponse HTTP et retourne son contenu JSON.

        HTTPX ne transforme pas automatiquement les réponses non-2xx
        en exceptions : cette méthode centralise donc ce comportement.
        """

        if response.is_error:
            try:
                error_payload = (
                    response.json()
                    if response.content
                    else None
                )
            except ValueError:
                error_payload = None

            raise APIClientError(
                message=self._error_message(response),
                status_code=response.status_code,
                payload=error_payload,
            )

        if response.status_code == 204:
            return None

        if not response.content:
            return None

        try:
            return response.json()
        except ValueError as exc:
            raise APIClientError(
                "La réponse du serveur n'est pas un JSON valide.",
                status_code=response.status_code,
            ) from exc

    def login(
        self,
        username: str,
        password: str,
    ) -> Dict[str, Any]:
        """
        Authentifie l'utilisateur.

        OAuth2PasswordRequestForm attend des données de formulaire,
        et non un corps JSON.
        """

        try:
            response = self.client.post(
                "/api/auth/login",
                data={
                    "username": username,
                    "password": password,
                    "grant_type": "password",
                },
                headers={
                    "Accept": "application/json",
                },
            )
        except httpx.HTTPError as exc:
            raise APIClientError(
                f"Impossible de joindre l'API : {exc}"
            ) from exc

        data = self._handle_response(response)

        if not isinstance(data, dict):
            raise APIClientError(
                "Réponse d'authentification invalide."
            )

        token = data.get("access_token")

        if not token:
            raise APIClientError(
                "Le serveur n'a pas retourné de token."
            )

        self.token = token

        return data

    def logout(self) -> None:
        """Efface le token local et ferme la session logique."""

        self.token = None

    def get_current_user(self) -> Dict[str, Any]:
        """Récupère l'utilisateur authentifié."""

        try:
            response = self.client.get(
                "/api/users/me",
                headers=self._headers(),
            )
        except httpx.HTTPError as exc:
            raise APIClientError(
                f"Impossible de joindre l'API : {exc}"
            ) from exc

        data = self._handle_response(response)

        if not isinstance(data, dict):
            raise APIClientError(
                "Réponse utilisateur invalide."
            )

        return data

    def health_check(self) -> Dict[str, Any]:
        """Vérifie que l'API est accessible."""

        try:
            response = self.client.get(
                "/health",
                headers=self._headers(authenticated=False),
            )
        except httpx.HTTPError as exc:
            raise APIClientError(
                f"Impossible de joindre l'API : {exc}"
            ) from exc

        data = self._handle_response(response)

        if not isinstance(data, dict):
            raise APIClientError(
                "Réponse de santé invalide."
            )

        return data

    def request(
        self,
        method: str,
        path: str,
        *,
        authenticated: bool = True,
        **kwargs: Any,
    ) -> Any:
        """
        Méthode générique pour les futurs services client.

        Exemple :

            client.request(
                "GET",
                "/api/students",
            )

        Pour un formulaire multipart, utilisez `files` et `data`.
        Pour du JSON, utilisez `json`.
        """

        try:
            response = self.client.request(
                method=method,
                url=path,
                headers=self._headers(authenticated),
                **kwargs,
            )
        except httpx.HTTPError as exc:
            raise APIClientError(
                f"Impossible de joindre l'API : {exc}"
            ) from exc

        return self._handle_response(response)

    def close(self) -> None:
        """Ferme proprement la connexion HTTP."""

        self.client.close()

    def __enter__(self) -> "APIClient":
        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ) -> None:
        self.close()


