from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Optional

import yaml


@dataclass
class OpenApiEndpointSummary:
    path: str
    method: str
    has_security: bool
    security_schemes: list[str] = field(default_factory=list)
    sensitive_fields: list[str] = field(default_factory=list)


@dataclass
class OpenApiInspectionResult:
    parsed: bool
    title: str = ""
    version: str = ""
    security_scheme_names: list[str] = field(default_factory=list)
    endpoints: list[OpenApiEndpointSummary] = field(default_factory=list)
    unauthenticated_endpoints: list[str] = field(default_factory=list)
    error: Optional[str] = None


_SENSITIVE_SCHEMA_FIELDS = {
    "ssn",
    "dob",
    "birth_date",
    "patient_id",
    "mrn",
    "diagnosis",
    "password",
    "token",
    "secret",
    "email",
    "phone",
    "address",
}


def inspect_openapi_spec(raw_spec: str) -> OpenApiInspectionResult:
    """Safely parse a user-provided OpenAPI JSON or YAML specification."""
    if not raw_spec or not raw_spec.strip():
        return OpenApiInspectionResult(parsed=False, error="Empty OpenAPI specification.")

    data: Any
    try:
        data = json.loads(raw_spec)
    except json.JSONDecodeError:
        try:
            data = yaml.safe_load(raw_spec)
        except yaml.YAMLError as exc:
            return OpenApiInspectionResult(parsed=False, error=f"Invalid JSON/YAML spec: {exc}")

    if not isinstance(data, dict) or "paths" not in data:
        return OpenApiInspectionResult(parsed=False, error="Specification missing 'paths' object.")

    info = data.get("info") if isinstance(data.get("info"), dict) else {}
    components = data.get("components") if isinstance(data.get("components"), dict) else {}
    sec_schemes_obj = components.get("securitySchemes") if isinstance(components.get("securitySchemes"), dict) else {}
    global_security = data.get("security") if isinstance(data.get("security"), list) else []

    endpoints: list[OpenApiEndpointSummary] = []
    unauthenticated: list[str] = []

    paths = data.get("paths") if isinstance(data.get("paths"), dict) else {}
    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method in ("get", "post", "put", "patch", "delete"):
            op = path_item.get(method)
            if not isinstance(op, dict):
                continue
            op_sec = op.get("security") if isinstance(op.get("security"), list) else global_security
            has_security = bool(op_sec)
            scheme_names: list[str] = []
            for entry in op_sec:
                if isinstance(entry, dict):
                    scheme_names.extend(str(k) for k in entry.keys())

            sensitive_found: list[str] = []
            raw_op_str = json.dumps(op).lower()
            for kw in _SENSITIVE_SCHEMA_FIELDS:
                if kw in raw_op_str:
                    sensitive_found.append(kw)

            summary = OpenApiEndpointSummary(
                path=str(path),
                method=method.upper(),
                has_security=has_security,
                security_schemes=scheme_names,
                sensitive_fields=sorted(sensitive_found),
            )
            endpoints.append(summary)
            if not has_security:
                unauthenticated.append(f"{method.upper()} {path}")

    return OpenApiInspectionResult(
        parsed=True,
        title=str(info.get("title", "API Specification")),
        version=str(info.get("version", "")),
        security_scheme_names=[str(k) for k in sec_schemes_obj.keys()],
        endpoints=endpoints,
        unauthenticated_endpoints=unauthenticated,
    )
