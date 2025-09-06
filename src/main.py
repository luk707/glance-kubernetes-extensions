from typing import Optional

from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import humanize
from kubernetes import client
import uvicorn

from dependencies.kubernetes_client import KubernetesClientDependency

TAGS_METADATA = [
    {
        "name": "Glance Extensions",
        "description": (
            "Endpoints that render embeddable widget content for the "
            "[Glance](https://github.com/glanceapp/glance) app. "
            "Responses are HTML *fragments* accompanied by Glance-specific headers."
        ),
        "externalDocs": {
            "description": "Glance project on GitHub",
            "url": "https://github.com/glanceapp/glance",
        },
    },
]

app = FastAPI(
    title="Glance Kubernetes Extensions",
    docs_url=None,
    redoc_url=None,
    description="A lightweight service exposing Kubernetes cluster resources through [Glance](https://github.com/glanceapp/glance) app.",
    version="0.1.5",
    openapi_tags=TAGS_METADATA,
)
templates = Jinja2Templates(directory="src/templates")

GLANCE_HEADERS = {
    "Widget-Title": {
        "description": "Title shown by Glance for this widget.",
        "schema": {"type": "string"},
    },
    "Widget-Title-URL": {
        "description": "Optional URL Glance links the title to.",
        "schema": {"type": "string", "format": "uri"},
    },
    "Widget-Content-Frameless": {
        "description": "Whether Glance should render the widget without a frame.",
        "schema": {"type": "string", "enum": ["true", "false"]},
    },
    "Widget-Content-Type": {
        "description": (
            "The content type Glance should expect. For these endpoints it is always 'html' "
            "because the response is an embeddable HTML fragment."
        ),
        "schema": {"type": "string", "enum": ["html"]},
    },
}

HTML_200_RESPONSE = {
    200: {
        "description": (
            "An **HTML fragment** intended for Glance to embed inside a widget. "
            "This is not a standalone HTML page."
        ),
        "content": {
            "text/html": {
                "examples": {
                    "fragment": {
                        "summary": "Minimal fragment example",
                        "value": '<div class="grid">…</div>',
                    }
                }
            }
        },
        "headers": GLANCE_HEADERS,
    }
}


@app.get(
    "/nodes",
    response_class=HTMLResponse,
    summary="Render a 'Nodes' widget (Glance)",
    tags=["Glance Extensions"],
    responses=HTML_200_RESPONSE,
)
def get_nodes(
    request: Request,
    kubernetes_client: KubernetesClientDependency,
    title: str = Query(
        "Nodes",
        description="Widget title returned via the 'Widget-Title' header.",
        examples={"default": {"value": "Nodes"}},
    ),
    title_url: Optional[str] = Query(
        None,
        description="Optional hyperlink for the title (returned via header).",
        examples={"docs": {"value": "https://kubernetes.io/"}},
    ),
    frameless: Optional[bool] = Query(
        False,
        description=(
            "If true, returns 'Widget-Content-Frameless: true' to let Glance render "
            "without its default frame."
        ),
        examples={"on": {"value": True}},
    ),
):
    """
    Build data for the **Nodes** widget and render it as an HTML **fragment** using
    the `nodes.html.j2` Jinja template. The fragment is meant to be **embedded** by Glance.


    Data sources:
    - `CoreV1Api.list_node()` for node inventory and capacities.
    - `CustomObjectsApi.list_cluster_custom_object(group="metrics.k8s.io", …)` for usage.


    Notes:
    - CPU usage is derived from metrics (nanocores) and compared to capacity (cores).
    - Memory values are converted to bytes for calculation and humanized for display.
    - Glance-specific headers convey title, optional link, and frameless preference.
    """
    core_v1_api = client.CoreV1Api(kubernetes_client)
    custom_objects_api = client.CustomObjectsApi(kubernetes_client)

    nodes = core_v1_api.list_node()
    node_metrics = custom_objects_api.list_cluster_custom_object(
        group="metrics.k8s.io",
        version="v1beta1",
        plural="nodes",
    )

    template_context = {"nodes": []}

    for node in nodes.items:
        name = node.metadata.name

        metrics = next(
            (
                item
                for item in node_metrics.get("items", [])
                if item["metadata"]["name"] == name
            ),
            None,
        )

        architecture = node.status.node_info.architecture
        cpu_capacity = int(node.status.capacity["cpu"])
        cpu_usage = int(metrics["usage"]["cpu"].replace("n", "")) / 1e9
        cpu_usage_percent = (cpu_usage / cpu_capacity) * 100.0
        memory_capacity = int(node.status.capacity["memory"].replace("Ki", "")) * 1_024
        memory_capacity_display = humanize.naturalsize(memory_capacity, binary=True)
        memory_capacity_display_value, memory_capacity_display_unit = (
            memory_capacity_display.split()
        )
        memory_usage = int(metrics["usage"]["memory"].replace("Ki", "")) * 1_024
        memory_usage_display = humanize.naturalsize(memory_usage, binary=True)
        memory_usage_display_value, memory_usage_display_unit = (
            memory_usage_display.split()
        )
        memory_usage_percent = (memory_usage / memory_capacity) * 100.0

        template_context["nodes"].append(
            {
                "name": name,
                "architecture": architecture,
                "cpu_capacity": cpu_capacity,
                "cpu_usage": cpu_usage,
                "cpu_usage_percent": cpu_usage_percent,
                "memory_capacity": memory_capacity,
                "memory_capacity_display_value": memory_capacity_display_value,
                "memory_capacity_display_unit": memory_capacity_display_unit,
                "memory_usage": memory_usage,
                "memory_usage_display_value": memory_usage_display_value,
                "memory_usage_display_unit": memory_usage_display_unit,
                "memory_usage_percent": memory_usage_percent,
            }
        )

    return templates.TemplateResponse(
        request=request,
        name="nodes.html.j2",
        context=template_context,
        headers={
            "Widget-Title": title,
            "Widget-Title-URL": title_url or "",
            "Widget-Content-Frameless": "true" if frameless else "false",
            "Widget-Content-Type": "html",
        },
    )


@app.get(
    "/pods",
    response_class=HTMLResponse,
    summary="Render a 'Pods' widget (Glance)",
    tags=["Glance Extensions"],
    responses=HTML_200_RESPONSE,
)
def get_pods(
    request: Request,
    kubernetes_client: KubernetesClientDependency,
    title: str = Query("Pods", description="Widget title header."),
    title_url: Optional[str] = Query(
        None, description="Optional hyperlink for the title."
    ),
    frameless: Optional[bool] = Query(
        False, description="Render without Glance frame."
    ),
):
    """
    Build data for the **Pods** widget across **all namespaces** and render an HTML
    **fragment** using the `pods.html.j2` template for Glance to embed.


    Each entry includes: name, namespace, phase, node name (if scheduled), start time.
    """
    core_v1_api = client.CoreV1Api(kubernetes_client)

    pods = core_v1_api.list_pod_for_all_namespaces()

    pod_list = []
    for pod in pods.items:
        pod_info = {
            "name": pod.metadata.name,
            "namespace": pod.metadata.namespace,
            "status": pod.status.phase,
            "node": pod.spec.node_name or "N/A",
            "start_time": pod.status.start_time,
        }
        pod_list.append(pod_info)

    return templates.TemplateResponse(
        request=request,
        name="pods.html.j2",
        context={"pods": pod_list, "data": pods},
        headers={
            "Widget-Title": title,
            "Widget-Title-URL": title_url or "",
            "Widget-Content-Frameless": "true" if frameless else "false",
            "Widget-Content-Type": "html",
        },
    )


@app.get(
    "/deployments",
    response_class=HTMLResponse,
    summary="Render a 'Deployments' widget (Glance)",
    tags=["Glance Extensions"],
    responses=HTML_200_RESPONSE,
)
def get_deployments(
    request: Request,
    kubernetes_client: KubernetesClientDependency,
    title: str = Query("Deployments", description="Widget title header."),
    title_url: Optional[str] = Query(
        None, description="Optional hyperlink for the title."
    ),
    frameless: Optional[bool] = Query(
        False, description="Render without Glance frame."
    ),
):
    """
    Build data for the **Deployments** widget across all namespaces and render an
    HTML **fragment** using the `deployments.html.j2` template for Glance to embed.


    Each entry includes: name, namespace, creation timestamp, desired vs available
    replicas, and condition statuses (e.g., Available, Progressing).
    """
    apps_v1_api = client.AppsV1Api(kubernetes_client)
    deployments = apps_v1_api.list_deployment_for_all_namespaces()

    deployment_list = []
    for deploy in deployments.items:
        conditions = {c.type: c.status for c in (deploy.status.conditions or [])}

        deploy_info = {
            "name": deploy.metadata.name,
            "namespace": deploy.metadata.namespace,
            "created_at": deploy.metadata.creation_timestamp,
            "available": deploy.status.available_replicas or 0,
            "desired": deploy.status.replicas or 0,
            "conditions": conditions,  # e.g. {"Available": "True", "Progressing": "True"}
        }
        deployment_list.append(deploy_info)

    return templates.TemplateResponse(
        request=request,
        name="deployments.html.j2",
        context={"deployments": deployment_list},
        headers={
            "Widget-Title": title,
            "Widget-Title-URL": title_url or "",
            "Widget-Content-Frameless": "true" if frameless else "false",
            "Widget-Content-Type": "html",
        },
    )


if __name__ == "__main__":
    config = uvicorn.Config("main:app", port=8000, log_level="info")
    server = uvicorn.Server(config)
    server.run()
