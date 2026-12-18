from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator

from tender_assistant.domain.base import ModeleDomaine

Heure = Annotated[str, Field(pattern=r"^(([01]\d|2[0-3]):[0-5]\d|24:00)$")]


class Jour(StrEnum):
    LUNDI = "lundi"
    MARDI = "mardi"
    MERCREDI = "mercredi"
    JEUDI = "jeudi"
    VENDREDI = "vendredi"
    SAMEDI = "samedi"
    DIMANCHE = "dimanche"


class UniteDelai(StrEnum):
    HEURES_OUVREES = "heures_ouvrees"
    HEURES_CALENDAIRES = "heures_calendaires"
    JOURS_OUVRES = "jours_ouvres"
    JOURS_CALENDAIRES = "jours_calendaires"


LIBELLES_UNITES = {
    UniteDelai.HEURES_OUVREES: "heures ouvrées",
    UniteDelai.HEURES_CALENDAIRES: "heures calendaires",
    UniteDelai.JOURS_OUVRES: "jours ouvrés",
    UniteDelai.JOURS_CALENDAIRES: "jours calendaires",
}


class PlageHoraire(ModeleDomaine):
    jours: Annotated[tuple[Jour, ...], Field(min_length=1)]
    debut: Heure
    fin: Heure

    @field_validator("jours")
    @classmethod
    def trier_les_jours(cls, jours):
        return tuple(jour for jour in Jour if jour in jours)

    @model_validator(mode="after")
    def verifier_ordre(self):
        if en_minutes(self.debut) >= en_minutes(self.fin):
            raise ValueError("la plage doit commencer avant de finir")

        return self


class Delai(ModeleDomaine):
    valeur: Annotated[Decimal, Field(gt=0)]
    unite: UniteDelai


class EcartPlage(ModeleDomaine):
    """Les valeurs sont lues dans les documents ; les écarts sont calculés ici."""

    type: Literal["plage"] = "plage"
    demande: PlageHoraire
    offre: PlageHoraire

    @property
    def minutes_manquantes_debut(self) -> int:
        debut_couvert = min(en_minutes(self.offre.debut), en_minutes(self.demande.fin))

        return max(0, debut_couvert - en_minutes(self.demande.debut))

    @property
    def minutes_manquantes_fin(self) -> int:
        fin_couverte = max(en_minutes(self.offre.fin), en_minutes(self.demande.debut))

        return max(0, en_minutes(self.demande.fin) - fin_couverte)

    @property
    def jours_manquants(self) -> tuple[Jour, ...]:
        return tuple(
            jour
            for jour in Jour
            if jour in self.demande.jours and jour not in self.offre.jours
        )

    @property
    def respecte(self) -> bool:
        return not (
            self.minutes_manquantes_debut
            or self.minutes_manquantes_fin
            or self.jours_manquants
        )

    @property
    def resume(self) -> str:
        if self.respecte:
            return "La plage demandée est entièrement couverte."

        manques = []
        if self.minutes_manquantes_debut:
            manques.append(f"{formater_duree(self.minutes_manquantes_debut)} au début")
        if self.minutes_manquantes_fin:
            manques.append(f"{formater_duree(self.minutes_manquantes_fin)} à la fin")
        if self.jours_manquants:
            manques.append(f"les jours suivants : {', '.join(self.jours_manquants)}")

        return f"Il manque {' ; '.join(manques)}."


class EcartDelai(ModeleDomaine):
    """limite_exclue vaut True pour « moins de 2 h », False pour « 2 h maximum »."""

    type: Literal["delai"] = "delai"
    demande: Delai
    offre: Delai
    limite_exclue: bool

    @model_validator(mode="after")
    def verifier_unites(self):
        if self.demande.unite != self.offre.unite:
            raise ValueError("deux unités différentes ne se comparent pas")

        return self

    @property
    def depassement(self) -> Decimal:
        return max(Decimal(0), self.offre.valeur - self.demande.valeur)

    @property
    def respecte(self) -> bool:
        if self.limite_exclue:
            return self.offre.valeur < self.demande.valeur

        return self.offre.valeur <= self.demande.valeur

    @property
    def resume(self) -> str:
        if self.respecte:
            return "Le délai demandé est respecté."

        if not self.depassement:
            return "Le délai proposé doit être strictement inférieur à la limite."

        unite = LIBELLES_UNITES[self.demande.unite]

        return f"Dépassement : {formater_nombre(self.depassement)} {unite}."


Ecart = Annotated[EcartPlage | EcartDelai, Field(discriminator="type")]


def en_minutes(heure: str) -> int:
    heures, minutes = heure.split(":")

    return int(heures) * 60 + int(minutes)


def formater_duree(minutes: int) -> str:
    heures, reste = divmod(minutes, 60)
    if not heures:
        return f"{reste} min"

    return f"{heures} h {reste:02d}" if reste else f"{heures} h"


def formater_nombre(valeur: Decimal) -> str:
    return f"{valeur.normalize():f}".replace(".", ",")
