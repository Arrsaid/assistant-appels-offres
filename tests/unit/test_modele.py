import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest
from pydantic import BaseModel, ConfigDict

from tender_assistant.adapters.modele import ModeleOpenAI, creer_modele
from tender_assistant.workflow.ports import ReponseInvalide


class Couleur(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nom: str


@pytest.fixture
def faux_openai(monkeypatch):
    """Serveur local qui imite OpenAI : aucun appel réseau, aucune clé."""
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    echange = {
        "message": {"role": "assistant", "content": '{"nom": "bleu"}'},
        "fin": "stop",
        "echecs_avant_succes": 0,
        "recues": [],
    }

    class Gestionnaire(BaseHTTPRequestHandler):
        def log_message(self, *arguments):
            pass

        def do_POST(self):
            longueur = int(self.headers["content-length"])
            echange["recues"].append(json.loads(self.rfile.read(longueur)))

            if len(echange["recues"]) <= echange["echecs_avant_succes"]:
                return self.envoyer(429, {"error": {"message": "Trop de demandes"}})

            return self.envoyer(
                200,
                {
                    "id": "essai",
                    "object": "chat.completion",
                    "created": 1,
                    "model": "gpt-5.6-luna",
                    "choices": [
                        {
                            "index": 0,
                            "message": echange["message"],
                            "finish_reason": echange["fin"],
                        }
                    ],
                    "usage": {
                        "prompt_tokens": 120,
                        "completion_tokens": 30,
                        "total_tokens": 150,
                    },
                },
            )

        def envoyer(self, code, corps):
            self.send_response(code)
            self.send_header("content-type", "application/json")
            self.send_header("retry-after", "0")
            self.end_headers()
            self.wfile.write(json.dumps(corps).encode())

    serveur = HTTPServer(("127.0.0.1", 0), Gestionnaire)
    Thread(target=serveur.serve_forever, daemon=True).start()
    echange["adresse"] = f"http://127.0.0.1:{serveur.server_port}/v1"

    yield echange

    serveur.shutdown()
    serveur.server_close()


def demander(echange):
    modele = creer_modele(
        "gpt-5.6-luna",
        base_url=echange["adresse"],
        api_key="cle-de-test",
    )

    return ModeleOpenAI(modele).demander(Couleur, "Règles", "Contenu")


def test_une_reponse_conforme_est_convertie(faux_openai):
    reponse = demander(faux_openai)

    assert reponse.contenu == Couleur(nom="bleu")
    assert (reponse.jetons_entree, reponse.jetons_sortie) == (120, 30)


def test_la_demande_impose_le_schema_et_n_est_pas_conservee(faux_openai):
    demander(faux_openai)

    recue = faux_openai["recues"][0]
    schema = recue["response_format"]["json_schema"]
    assert schema["strict"] is True
    assert schema["schema"]["additionalProperties"] is False
    assert recue["store"] is False
    assert "tools" not in recue
    assert [m["content"] for m in recue["messages"]] == ["Règles", "Contenu"]


def test_un_serveur_sature_est_rappele(faux_openai):
    faux_openai["echecs_avant_succes"] = 2

    assert demander(faux_openai).contenu.nom == "bleu"
    assert len(faux_openai["recues"]) == 3


@pytest.mark.parametrize(
    ("message", "fin", "motif"),
    [
        ({"content": '{"nom": "bl'}, "length", "tronquée"),
        ({"content": ""}, "content_filter", "filtre"),
        ({"content": '{"nom": 12}'}, "stop", "hors format"),
        ({"content": None, "refusal": "Je refuse."}, "stop", "refus"),
    ],
)
def test_une_reponse_inexploitable_est_traduite(faux_openai, message, fin, motif):
    faux_openai["message"] = {"role": "assistant"} | message
    faux_openai["fin"] = fin

    with pytest.raises(ReponseInvalide, match=motif):
        demander(faux_openai)
