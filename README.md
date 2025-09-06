# glance-kubernetes-extensions

A small web server that can serve kubernetes extensions for [glance](https://github.com/glanceapp/glance).

![Screenshot of glance-kubernetes-extensions](./screenshot.png)

## Configuration

A config file is used to point the service to your kubernetes api. The following
options are available:

```toml
[kubernetes-api]
host = "http://localhost:8001" # The host url of your kubernetes api
# verify_ssl = true (used to disable ssl verification)
```

## Available extensions

### Nodes

The nodes extension gives you an overview of all nodes in your cluster, and their CPU / RAM usage.

![Nodes extension](nodes-extension.png)

This extension can be added with the following yaml to your `glance.yaml` config:

```yml
- type: extension
  cache: 1s # Setting the cache low will make this widget more up-to-date
  url: ${GLANCE_KUBERNETES_EXTENSIONS}/nodes
  allow-potentially-dangerous-html: true
  parameters:
    title: Nodes # The title of the widget
    title_url: https://google.com # The URL when you click on the title
    frameless: false # Optionally remove the frame around the widget
```

## Local development

A docker compose file is added for ease of development.

To test changes simply run `docker compose up`.

The local config.toml will be used in development which is conveniently mapped
to the URL used by `kubectl proxy`.
