"""Minimal Flask application used to demonstrate deployment on Amazon EKS.

The app intentionally exposes two endpoints:

* ``/``        - a simple landing endpoint returning JSON metadata.
* ``/health``  - a lightweight health endpoint used by Kubernetes liveness
                 and readiness probes (and by the ALB target group health
                 check).

Configuration is read from environment variables so the same image can be
promoted across environments. In Kubernetes these values are supplied via a
ConfigMap (see ``k8s/configmap.yaml`` / the Helm chart).
"""

import os

from flask import Flask, jsonify

app = Flask(__name__)

# Values surfaced through a ConfigMap in Kubernetes. Defaults keep the app
# runnable locally without any extra configuration.
APP_ENVIRONMENT = os.environ.get("APP_ENVIRONMENT", "local")
APP_MESSAGE = os.environ.get("APP_MESSAGE", "Hello from Flask on Amazon EKS!")
APP_VERSION = os.environ.get("APP_VERSION", "1.0.0")


@app.route("/")
def index():
    """Return basic service metadata as JSON."""
    return jsonify(
        message=APP_MESSAGE,
        environment=APP_ENVIRONMENT,
        version=APP_VERSION,
    )


@app.route("/health")
def health():
    """Return a 200 response for liveness/readiness probes."""
    return jsonify(status="ok"), 200


if __name__ == "__main__":
    # Local development entrypoint only. In containers the app is served by
    # gunicorn (see the Dockerfile), never the Flask development server.
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
