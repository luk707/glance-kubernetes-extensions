import os
from typing import Annotated

from fastapi import Depends
from kubernetes import client

from dependencies.configuration import ConfigurationDependency


def get_kubernetes_client(
    configuration: ConfigurationDependency,
) -> client.CoreV1Api:
    client_configuration = client.Configuration()
    client_configuration.debug = True
    client_configuration.host = str(configuration.kubernetes_api.host).rstrip("/")
    client_configuration.verify_ssl = configuration.kubernetes_api.verify_ssl
    KUBERNETES_API_TOKEN = os.getenv("KUBERNETES_API_TOKEN")
    if KUBERNETES_API_TOKEN:
        client_configuration.api_key["authorization"] = KUBERNETES_API_TOKEN
        client_configuration.api_key_prefix["authorization"] = "Bearer"
    api_client = client.ApiClient(client_configuration)
    return api_client


KubernetesClientDependency = Annotated[
    client.ApiClient,
    Depends(get_kubernetes_client),
]
