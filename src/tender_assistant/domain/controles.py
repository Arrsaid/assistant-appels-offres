from collections.abc import Iterable, Mapping

from tender_assistant.domain.base import ModeleDomaine, TexteNonVide
from tender_assistant.domain.citations import Verdict, verifier_citation
from tender_assistant.domain.documents import Document
from tender_assistant.domain.modeles import Citation


class Anomalie(ModeleDomaine):
    """Un problème à corriger, ou à signaler au relecteur."""

    element: TexteNonVide
    motif: TexteNonVide
    detail: TexteNonVide


def controler_citations(
    element: str,
    citations: Iterable[Citation],
    documents: Mapping[str, Document],
) -> tuple[Anomalie, ...]:
    anomalies = []

    for citation in citations:
        verdict = verifier_citation(citation, documents)
        if verdict != Verdict.VERIFIEE:
            anomalies.append(
                Anomalie(element=element, motif=verdict, detail=citation.extrait)
            )

    return tuple(anomalies)
