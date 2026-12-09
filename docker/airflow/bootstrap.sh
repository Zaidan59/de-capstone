#!/usr/bin/env bash
set -euo pipefail
export HOP_CONFIG_FOLDER="${HOP_CONFIG_FOLDER:-/opt/airflow/hop-config}"
export HOP_AUDIT_FOLDER="${HOP_AUDIT_FOLDER:-$HOP_CONFIG_FOLDER/audit}"
mkdir -p "$HOP_CONFIG_FOLDER" "$HOP_AUDIT_FOLDER"
cd /opt/hop
PROJECT=/opt/lab/workspace/hop-project
SECRETS_FILE="$HOP_CONFIG_FOLDER/docker-secrets.json"
./hop-conf.sh -cfg "$SECRETS_FILE" -cfv "LAB_DB_PASSWORD=${LAB_DB_PASSWORD:-},LAB_MYSQL_PASSWORD=${LAB_MYSQL_PASSWORD:-}"
python3 - <<'PY'
import json, os
from pathlib import Path

cfg_folder = Path(os.environ["HOP_CONFIG_FOLDER"])
cfg_file = cfg_folder / "hop-config.json"
data = json.loads(cfg_file.read_text(encoding="utf-8")) if cfg_file.exists() else {}
pc = data.setdefault("projectsConfig", {})
pc["enabled"] = True
pc["defaultProject"] = "capstone-local"
pc["defaultEnvironment"] = "docker-local"
pc.setdefault("defaultProjectConfigFile", "project-config.json")
pc["projectConfigurations"] = [
    {
        "projectName": "capstone-local",
        "projectHome": "/opt/lab/workspace/hop-project",
        "configFilename": "project-config.json",
        "readOnly": True,
        "group": None,
        "tags": [],
        "tagsAsDisplayString": "",
    }
]
pc["lifecycleEnvironments"] = [
    {
        "name": "docker-local",
        "purpose": "Development",
        "projectName": "capstone-local",
        "canvasText": None,
        "configurationFiles": [
            "/opt/lab/workspace/hop-project/environments/docker-local.json",
            str(cfg_folder / "docker-secrets.json"),
        ],
        "attributesMap": {},
    }
]
cfg_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
exec airflow standalone
