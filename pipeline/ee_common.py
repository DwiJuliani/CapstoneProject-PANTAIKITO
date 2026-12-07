"""Google Earth Engine initialisation shared by the pipeline stages.

Credentials are never stored in this repository. Resolution order:

1. Service account, when GEE_SA_EMAIL and GEE_SA_KEY are set in the environment.
2. Local user credentials created by `earthengine authenticate`.

The cloud project id is read from GEE_PROJECT, which Earth Engine requires for
every call since the legacy (project-less) mode was retired.
"""

from __future__ import annotations

import os
from typing import Optional

import ee


def init_ee(project: Optional[str] = None) -> str:
    """Initialise Earth Engine and return the project id that was used."""
    project = project or os.environ.get("GEE_PROJECT")
    if not project:
        raise RuntimeError(
            "GEE_PROJECT is not set. Export the Earth Engine cloud project id, "
            "e.g. export GEE_PROJECT=my-project-123456"
        )

    sa_email = os.environ.get("GEE_SA_EMAIL")
    sa_key = os.environ.get("GEE_SA_KEY")

    if sa_email and sa_key:
        if not os.path.exists(sa_key):
            raise FileNotFoundError(f"GEE_SA_KEY does not exist: {sa_key}")
        credentials = ee.ServiceAccountCredentials(sa_email, sa_key)
        ee.Initialize(credentials, project=project)
    else:
        ee.Initialize(project=project)

    return project
