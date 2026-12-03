from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

TexteNonVide = Annotated[str, Field(min_length=1)]


class Nature(StrEnum):
    OBLIGATOIRE = "obligatoire"
    SOUHAITEE = "souhaitee"
    NON_PRECISEE = "non_precisee"


class Statut(StrEnum):
    COUVERT_DECLARATIF = "couvert_declaratif"
    A_CONFIRMER = "a_confirmer"
    ECART_EXPLICITE = "ecart_explicite"
    NON_FOURNI = "non_fourni"


STATUTS_A_PROUVER = {Statut.COUVERT_DECLARATIF, Statut.ECART_EXPLICITE}


class ModeleDomaine(BaseModel):
    """Réglages communs : aucun champ inconnu, aucune modification après coup."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
    )


class Citation(ModeleDomaine):
    document: Annotated[str, Field(pattern=r"^/(consultation|entreprise)/.+")]
    page: Annotated[int, Field(ge=1)] | None
    section: TexteNonVide
    extrait: TexteNonVide

    @property
    def vient_de_entreprise(self) -> bool:
        return self.document.startswith("/entreprise/")


class Exigence(ModeleDomaine):
    id: Annotated[str, Field(pattern=r"^EX-\d{2,}$")]
    description: TexteNonVide
    nature: Nature
    citations: Annotated[tuple[Citation, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def verifier_origine(self):
        if any(citation.vient_de_entreprise for citation in self.citations):
            raise ValueError("une exigence ne cite que la consultation")

        return self


class Constat(ModeleDomaine):
    exigence_id: Annotated[str, Field(pattern=r"^EX-\d{2,}$")] | None
    statut: Statut | None
    justification: TexteNonVide
    citations: tuple[Citation, ...]

    @model_validator(mode="after")
    def verifier_coherence(self):
        if (self.exigence_id is None) != (self.statut is None):
            raise ValueError("exigence_id et statut vont toujours ensemble")

        if self.statut in STATUTS_A_PROUVER and not any(
            citation.vient_de_entreprise for citation in self.citations
        ):
            raise ValueError(f"{self.statut} exige une citation de l’entreprise")

        return self
