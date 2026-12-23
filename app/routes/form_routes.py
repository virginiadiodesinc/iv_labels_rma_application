from flask import Blueprint, request, make_response
from urllib.parse import urlencode
import json
from app.services import field_registry as fr

form_bp = Blueprint("form", __name__)

BUILD_NAME_FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSehg1PE2cJoeuu5bt1RSSUdZJSZbNt0eep5bOiPkIJVG6tAoA/viewform"
BUILD_NAME_FIELD_MAP = {
    "full_build_name": "entry.794393829"
}

@form_bp.post("/submit_build_name_request_form/")
def submit_build_name_request_form():
    canonical = fr.canonical_from_form(request.form)

    params = {"usp": "pp_url"}
    for field, entry_id in BUILD_NAME_FIELD_MAP.items():
        raw = canonical.get(field)
        values = [v for v in (raw if isinstance(raw, (list, tuple)) else [raw]) if v]
        if values:
            params[entry_id] = values

    url = f"{BUILD_NAME_FORM_URL}?{urlencode(params, doseq=True)}"

    response = make_response("", 204)
    response.headers["HX-Trigger"] = json.dumps({"openGoogleForm": {"url": url}})
    return response