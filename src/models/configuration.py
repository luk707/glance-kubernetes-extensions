from pydantic import BaseModel, ConfigDict, HttpUrl


def to_kebab(snake: str) -> str:
    """Convert a snake_case string to kebab-case

    Args:
        snake: The string to convert.

    Returns:
        The converted kebab-case string.
    """
    return snake.replace("_", "-")


class KubernetesApiConfiguration(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_kebab,
        populate_by_name=True,
    )

    host: HttpUrl = "https://kubernetes.default.svc"
    verify_ssl: bool = False


class Configuration(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_kebab,
        populate_by_name=True,
    )

    kubernetes_api: KubernetesApiConfiguration
