from typing import Annotated

from pydantic import Field

from tender_assistant.domain.modeles import ModeleDomaine, TexteNonVide


class Page(ModeleDomaine):
    numero: Annotated[int, Field(ge=1)] | None
    texte: str


class Document(ModeleDomaine):
    """Un format non paginé contient une seule page, sans numéro."""

    chemin: TexteNonVide
    pages: Annotated[tuple[Page, ...], Field(min_length=1)]

    def trouver_page(self, numero: int | None) -> Page | None:
        return next((page for page in self.pages if page.numero == numero), None)
