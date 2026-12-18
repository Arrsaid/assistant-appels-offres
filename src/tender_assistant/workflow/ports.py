from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel


class ReponseInvalide(Exception):
    """Le modèle n’a pas rendu de réponse exploitable."""


@dataclass(frozen=True)
class Reponse[T: BaseModel]:
    contenu: T
    jetons_entree: int
    jetons_sortie: int


class Modele(Protocol):
    """Ce que le workflow attend d’un modèle, quel que soit le fournisseur."""

    def demander[T: BaseModel](
        self,
        schema: type[T],
        instructions: str,
        contenu: str,
    ) -> Reponse[T]: ...


class Agent(Protocol):
    """Un modèle qui peut explorer des fichiers avant de répondre."""

    def chercher[T: BaseModel](
        self,
        schema: type[T],
        instructions: str,
        demande: str,
        fichiers: Mapping[str, str],
    ) -> Reponse[T]: ...
