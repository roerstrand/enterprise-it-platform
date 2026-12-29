from dataclasses import dataclass

@dataclass(frozen=True)
class ConfigurationItemDto:
    id: int
    name: str
    ci_type: str
    environment: str
    owner_team_id: int | None
    owner_user_id: int | None

    @classmethod
    def from_model(cls, ci):
        return cls(ci.id, ci.name, ci.ci_type, ci.environment, ci.owner_team_id, ci.owner_user_id)

@dataclass(frozen=True)
class ConfigurationItemWithOwnerDto:
    ci: ConfigurationItemDto
    owner_name: str = ""
    owner_email: str = ""
