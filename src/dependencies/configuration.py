from functools import lru_cache
from typing import Annotated

from fastapi import Depends
import toml

from models.configuration import Configuration


@lru_cache
def get_configuration() -> Configuration:
    with open("config.toml", "r") as f:
        return Configuration(**toml.load(f))


ConfigurationDependency = Annotated[
    Configuration,
    Depends(get_configuration),
]
