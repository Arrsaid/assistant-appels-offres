from deepagents import (
    FilesystemMiddleware,
    GeneralPurposeSubagentProfile,
    HarnessProfile,
    create_deep_agent,
    register_harness_profile,
)
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ToolCallLimitMiddleware,
)
from langchain_core.language_models import BaseChatModel

from tender_assistant.adapters.modele import creer_modele

OUTILS_AUTORISES = ["ls", "read_file", "glob", "grep"]
MAX_APPELS_MODELE = 40
MAX_APPELS_OUTILS = 80

# Retire l'outil « task », qui permet à l'agent de lancer des sous-agents.
register_harness_profile(
    "openai",
    HarnessProfile(
        general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
    ),
)


def construire_agent(modele: BaseChatModel, instructions: str, **options):
    return create_deep_agent(
        model=modele,
        system_prompt=instructions,
        middleware=[
            FilesystemMiddleware(tools=OUTILS_AUTORISES),
            ModelCallLimitMiddleware(
                run_limit=MAX_APPELS_MODELE,
                exit_behavior="error",
            ),
            ToolCallLimitMiddleware(
                run_limit=MAX_APPELS_OUTILS,
                exit_behavior="error",
            ),
        ],
        name="assistant-appels-offres",
        **options,
    )


def creer_agent(instructions: str, nom_modele: str):
    return construire_agent(
        creer_modele(nom_modele),
        instructions,
        memory=["/AGENTS.md"],
        skills=["/skills/"],
    )
