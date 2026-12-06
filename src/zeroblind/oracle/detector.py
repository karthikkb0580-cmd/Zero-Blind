import re
from collections.abc import Mapping

from zeroblind.oracle.models import FactStatus, ProjectFact
from zeroblind.oracle.registry import KnowledgeRegistry
from zeroblind.oracle.inference import InferenceEngine


FEATURE_ALIASES = {
    "authentication": (
        "authentication", "login", "log in", "sign in",
        "signin", "password authentication", "oauth", "sso",
        "user authentication"
    ),
    "user_accounts": (
        "user accounts", "user registration", "signup",
        "sign up", "login", "user profiles", "customer accounts"
    ),
    "user_owned_data": (
        "user-owned data", "personal dashboard",
        "private documents", "user files", "private profile",
        "personal records", "customer records"
    ),
    "sql_database": (
        "sql database", "postgresql", "postgres", "mysql",
        "sqlite", "mariadb", "sql server", "relational database"
    ),
    "untrusted_input": (
        "user input", "user-submitted data", "public forms",
        "search input", "form submissions", "user submissions",
        "user-controlled input", "external input"
    ),
    "persistent_data": (
        "persistent data", "database storage", "postgresql",
        "postgres", "mysql", "sqlite", "mongodb",
        "database", "store records", "persistent storage"
    ),
    "data_loss_unacceptable": (
        "data loss unacceptable", "critical business data",
        "financial records", "permanent records",
        "critical medical records"
    ),
    "backups": (
        "backup", "backups", "database backup",
        "automated backups", "snapshot backups"
    ),
    "multi_step_database_writes": (
        "database transactions", "multi-step writes",
        "inventory updates", "order processing",
        "money transfer", "multi-step database writes"
    ),
    "production_deployment": (
        "production deployment", "production environment",
        "public launch", "production server",
        "deploy to production", "live deployment"
    ),
    "network_service": (
        "web application", "website", "web server",
        "backend service", "rest api", "fastapi",
        "express server", "network service"
    ),
    "public_api": (
        "public api", "public endpoints",
        "public rest api", "public graphql api"
    ),
    "payments": (
        "payments", "payment gateway", "online payment",
        "online payments", "stripe", "razorpay",
        "checkout", "upi payments"
    ),
    "user_interface": (
        "user interface", "frontend", "website",
        "dashboard", "web application", "react",
        "mobile app", "landing page"
    ),
    "llm_application": (
        "llm", "large language model", "rag", "ai chatbot",
        "ai agent", "generative ai", "language model"
    ),
    "untrusted_content": (
        "user-uploaded documents", "uploaded documents",
        "external websites", "retrieved content",
        "user-generated content", "external documents",
        "web scraping"
    )
}


SPECIFIC_TECHNOLOGIES = {
    "postgresql", "postgres", "mysql", "sqlite",
    "mariadb", "sql server", "mongodb", "stripe",
    "razorpay", "oauth", "sso", "react", "fastapi",
    "express server", "upi payments"
}


CLAUSE_SEPARATOR = re.compile(
    r"[.!?;\n]+|\b(?:but|however|whereas|instead)\b"
)

SCOPE_SEPARATOR = re.compile(
    r"(?:\band\b|,)\s*"
    r"(?=(?:we\s+)?(?:use|add|include|enable|require|"
    r"support|build|create|implement|deploy|store|"
    r"accept|process|allow|handle|need|with|without|"
    r"no|not|avoid|exclude|consider|maybe|might|"
    r"could|will|must|should)\b)"
)

NEGATION = re.compile(
    r"\b(?:no|without|not|never|avoid|exclude|excluding|"
    r"don't|doesn't|won't|cannot|can't)\b"
)

UNCERTAINTY = re.compile(
    r"\b(?:maybe|might|could|may|if|unless|whether|"
    r"optional|consider|possibly|potentially|undecided|"
    r"not sure|not required|not necessary)\b"
)

UNCERTAIN_SUFFIX = re.compile(
    r"^\s*(?:(?:is|are|will be|would be)\s+)?"
    r"(?:optional|undecided|not required|not necessary|"
    r"might|could|may|if|possibly|potentially)\b"
)

NEGATIVE_SUFFIX = re.compile(
    r"^\s*(?:(?:is|are|will be)\s+)?"
    r"(?:disabled|excluded|unsupported|"
    r"not supported|not included|not used)\b"
)

CONDITIONAL = re.compile(
    r"\b(?:if|unless|whether)\b"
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
        self.inference = InferenceEngine()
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

    def _normalize(self, description: str) -> str:
        text = description.casefold().replace("’", "'")

        text = re.sub(
            r"\bnot only\b",
            "",
            text
        )

        text = re.sub(
            r"\bno data loss (?:is )?acceptable\b",
            "data loss unacceptable",
            text
        )

        text = re.sub(
            r"\bdata loss is unacceptable\b",
            "data loss unacceptable",
            text
        )

        return text

    def _clauses(self, description: str) -> tuple[str, ...]:
        clauses = []

        for fragment in CLAUSE_SEPARATOR.split(
            self._normalize(description)
        ):
            parts = (
                [fragment]
                if CONDITIONAL.search(fragment)
                else SCOPE_SEPARATOR.split(fragment)
            )

            for part in parts:
                normalized = re.sub(
                    r"\s+", " ", part
                ).strip()

                if normalized:
                    clauses.append(normalized)

        return tuple(clauses)

    def _classify(
        self,
        clause: str,
        match: re.Match
    ) -> str:
        prefix = clause[:match.start()]
        suffix = clause[match.end():]

        if (
            CONDITIONAL.search(clause)
            or UNCERTAINTY.search(prefix)
            or UNCERTAIN_SUFFIX.search(suffix)
        ):
            return "uncertain"

        negative = (
            NEGATION.search(prefix)
            or NEGATIVE_SUFFIX.search(suffix)
        )

        if negative:
            if match.group() in SPECIFIC_TECHNOLOGIES:
                return "uncertain"

            return "negative"

        if re.search(r"\bor\b", clause):
            return "uncertain"

        return "positive"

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

        clauses = self._clauses(description)
        facts = {}

        for feature in self.features:
            positive = set()
            negative = set()
            uncertain = set()

            for clause in clauses:
                for match in self.patterns[feature].finditer(clause):
                    classification = self._classify(
                        clause, match
                    )

                    if classification == "positive":
                        positive.add(clause)
                    elif classification == "negative":
                        negative.add(clause)
                    else:
                        uncertain.add(clause)

            if feature in confirmed:
                value = confirmed[feature]
                conflict = negative if value else positive

                source = "Explicit user confirmation"

                if conflict:
                    source += "; conflicts with inferred text"

                facts[feature] = ProjectFact(
                    feature,
                    value,
                    FactStatus.CONFIRMED,
                    source
                )

            elif positive and negative:
                facts[feature] = ProjectFact(
                    feature,
                    None,
                    FactStatus.UNKNOWN,
                    "Conflicting textual evidence"
                )

            elif uncertain:
                facts[feature] = ProjectFact(
                    feature,
                    None,
                    FactStatus.UNKNOWN,
                    "Uncertain textual evidence"
                )

            elif positive:
                facts[feature] = ProjectFact(
                    feature,
                    True,
                    FactStatus.ASSUMED,
                    " | ".join(sorted(positive))
                )

            elif negative:
                facts[feature] = ProjectFact(
                    feature,
                    False,
                    FactStatus.ASSUMED,
                    " | ".join(sorted(negative))
                )

            else:
                facts[feature] = ProjectFact(
                    feature,
                    None,
                    FactStatus.UNKNOWN,
                    "Insufficient evidence"
                )

        return self.inference.infer(facts)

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