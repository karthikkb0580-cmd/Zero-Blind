import re
from collections.abc import Mapping

from zeroblind.oracle.models import FactStatus, ProjectFact
from zeroblind.oracle.registry import KnowledgeRegistry


FEATURE_ALIASES: dict[str, tuple[str, ...]] = {
    "authentication": (
        "authentication",
        "login",
        "log in",
        "sign in",
        "signin",
        "password authentication",
        "oauth",
        "sso"
    ),
    "user_accounts": (
        "user accounts",
        "user registration",
        "signup",
        "sign up",
        "login",
        "user profiles"
    ),
    "user_owned_data": (
        "user-owned data",
        "personal dashboard",
        "private documents",
        "user files",
        "private profile",
        "personal records"
    ),
    "sql_database": (
        "sql database",
        "postgresql",
        "postgres",
        "mysql",
        "sqlite",
        "mariadb",
        "sql server",
        "relational database"
    ),
    "untrusted_input": (
        "user input",
        "user-submitted data",
        "public forms",
        "search input",
        "form submissions",
        "user submissions"
    ),
    "persistent_data": (
        "persistent data",
        "database storage",
        "postgresql",
        "postgres",
        "mysql",
        "sqlite",
        "mongodb",
        "database",
        "store records"
    ),
    "data_loss_unacceptable": (
        "no data loss acceptable",
        "critical business data",
        "financial records",
        "permanent records",
        "critical medical records"
    ),
    "backups": (
        "backup",
        "backups",
        "database backup",
        "automated backups",
        "snapshot backups"
    ),
    "multi_step_database_writes": (
        "database transactions",
        "multi-step writes",
        "inventory updates",
        "order processing",
        "money transfer",
        "multi-step database writes"
    ),
    "production_deployment": (
        "production deployment",
        "production environment",
        "public launch",
        "production server",
        "deploy to production",
        "live deployment"
    ),
    "network_service": (
        "web application",
        "website",
        "web server",
        "backend service",
        "rest api",
        "fastapi",
        "express server",
        "network service"
    ),
    "public_api": (
        "public api",
        "public endpoints",
        "open api",
        "public rest api",
        "public graphql api"
    ),
    "payments": (
        "payments",
        "payment gateway",
        "online payment",
        "online payments",
        "stripe",
        "razorpay",
        "checkout",
        "upi payments"
    ),
    "user_interface": (
        "user interface",
        "frontend",
        "website",
        "dashboard",
        "web application",
        "react",
        "mobile app",
        "landing page"
    ),
    "llm_application": (
        "llm",
        "large language model",
        "rag",
        "ai chatbot",
        "ai agent",
        "generative ai",
        "language model"
    ),
    "untrusted_content": (
        "user-uploaded documents",
        "uploaded documents",
        "external websites",
        "retrieved content",
        "user-generated content",
        "external documents",
        "web scraping"
    )
}


NEGATIVE_PREFIX = re.compile(
    r"\b(?:no|without|exclude|excluding|do not use|"
    r"does not use|not using|don't use)\s+(?:any\s+)?$"
)


UNCERTAIN_CLAUSE = re.compile(
    r"\b(?:maybe|might|could|if|whether|optional|consider|"
    r"not|never|no|without|exclude|excluding|avoid|"
    r"don't|doesn't|isn't|won't)\b"
)


CLAUSE_SEPARATOR = re.compile(
    r"[.!?;\n]+|\b(?:but|however|whereas)\b"
)


class FeatureDetector:
    def __init__(
        self,
        registry: KnowledgeRegistry | None = None
    ) -> None:
        self.registry = (
            registry if registry is not None
            else KnowledgeRegistry()
        )

        self.features = self.registry.features()

        self.patterns = {}

        for feature in self.features:
            aliases = FEATURE_ALIASES.get(
                feature,
                (feature.replace("_", " "),)
            )

            alternatives = "|".join(
                re.escape(alias)
                for alias in sorted(
                    aliases,
                    key=len,
                    reverse=True
                )
            )

            self.patterns[feature] = re.compile(
                rf"(?<!\w)(?:{alternatives})(?!\w)"
            )

    def detect(
        self,
        description: str,
        confirmed: Mapping[str, bool] | None = None
    ) -> dict[str, ProjectFact]:
        if not isinstance(description, str):
            raise TypeError(
                "Project description must be a string"
            )

        confirmed = (
            confirmed if confirmed is not None else {}
        )

        self._validate_confirmed(confirmed)

        normalized = description.casefold().replace(
            "’",
            "'"
        )

        clauses = tuple(
            re.sub(r"\s+", " ", clause).strip()
            for clause in CLAUSE_SEPARATOR.split(normalized)
            if clause.strip()
        )

        facts = {}

        for feature in self.features:
            positives = set()
            negatives = set()

            for clause in clauses:
                pattern = self.patterns[feature]

                for match in pattern.finditer(clause):
                    prefix = clause[:match.start()]

                    if NEGATIVE_PREFIX.search(prefix):
                        negatives.add(clause)
                    elif not UNCERTAIN_CLAUSE.search(clause):
                        positives.add(clause)

            if feature in confirmed:
                value = confirmed[feature]

                conflicting = (
                    negatives if value else positives
                )

                source = "Explicit user confirmation"

                if conflicting:
                    source += "; conflicts with inferred text"

                facts[feature] = ProjectFact(
                    name=feature,
                    value=value,
                    status=FactStatus.CONFIRMED,
                    source=source
                )

            elif positives and negatives:
                facts[feature] = ProjectFact(
                    name=feature,
                    value=None,
                    status=FactStatus.UNKNOWN,
                    source="Conflicting textual evidence"
                )

            elif positives:
                facts[feature] = ProjectFact(
                    name=feature,
                    value=True,
                    status=FactStatus.ASSUMED,
                    source=" | ".join(sorted(positives))
                )

            elif negatives:
                facts[feature] = ProjectFact(
                    name=feature,
                    value=False,
                    status=FactStatus.ASSUMED,
                    source=" | ".join(sorted(negatives))
                )

            else:
                facts[feature] = ProjectFact(
                    name=feature,
                    value=None,
                    status=FactStatus.UNKNOWN,
                    source="Insufficient evidence"
                )

        return facts

    def _validate_confirmed(
        self,
        confirmed: Mapping[str, bool]
    ) -> None:
        if not isinstance(confirmed, Mapping):
            raise TypeError(
                "Confirmed facts must be a mapping"
            )

        for feature, value in confirmed.items():
            if feature not in self.features:
                raise ValueError(
                    f"Unknown project feature: {feature}"
                )

            if type(value) is not bool:
                raise TypeError(
                    f"Confirmed fact must be boolean: {feature}"
                )