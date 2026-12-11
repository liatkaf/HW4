"""Platform-neutral Country Expert A v1 JSON contract."""

import json
import math
import re
import unicodedata

VERSION = "1.0"
AGENT_ID = "country-expert-a"
MAX_BATCH = 20
MAX_INPUT = 16_384
FIELDS = ("population", "population_reference_date", "area_km2", "continent", "capital")
UNITS = {"population": "people", "population_reference_date": None,
         "area_km2": "km²", "continent": None, "capital": None}
STATUSES = {"ok", "partial", "not_found", "ambiguous", "invalid_request", "error"}
SCOPES = {"country", "territory", "historical", "overlapping", "geographic", "unknown"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
FIELD = re.compile(r"[a-z][a-z0-9_]{0,39}\Z")
PUNCTUATION = " -.,'’ʼ()–‐‑"
SOURCE_KEYS = {"graph", "workbook", "sheet", "row", "source_url", "source_row", "retrieved"}
RESPONSE_KEYS = {"protocol_version", "request_id", "agent_id", "operation", "status",
                 "requested_country", "canonical_country", "entity_scope", "facts",
                 "provenance", "warnings", "candidates"}


def _fail(message):
    raise ValueError(message)


def is_country_name(value):
    return (
        isinstance(value, str) and 1 <= len(value) <= 120
        and any(char.isalpha() for char in value)
        and all(char.isalpha() or char in PUNCTUATION
                or unicodedata.category(char) in {"Mn", "Mc"} for char in value)
    )


def correlation(request):
    value = request.get("request_id") if isinstance(request, dict) else None
    return value if isinstance(value, str) and ID.fullmatch(value) else None


def parse_json(raw):
    def checked_pairs(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                _fail("duplicate JSON key")
            obj[key] = value
        return obj

    try:
        return json.loads(raw, object_pairs_hook=checked_pairs,
                          parse_constant=lambda _: _fail("invalid JSON number"))
    except (ValueError, RecursionError):
        _fail("malformed JSON")


def validate_request(request):
    if not isinstance(request, dict):
        _fail("request must be a JSON object")
    if request.get("protocol_version") != VERSION:
        _fail("unsupported protocol version")
    request_id = correlation(request)
    if request_id is None:
        _fail("invalid request ID")
    base = {"protocol_version", "request_id", "operation"}
    operation = request.get("operation", "lookup")
    if operation == "ping":
        if set(request) != base:
            _fail("ping accepts no lookup fields")
        return {"protocol_version": VERSION, "request_id": request_id, "operation": "ping"}
    if operation != "lookup" or not set(request) <= base | {"country", "countries", "fields"}:
        _fail("unsupported operation or request keys")
    is_batch = "countries" in request
    if is_batch == ("country" in request):
        _fail("provide exactly one of country or countries")
    countries = request["countries"] if is_batch else [request["country"]]
    if not isinstance(countries, list) or not 1 <= len(countries) <= MAX_BATCH:
        _fail("countries must contain one to twenty names")
    countries = [name.strip() if isinstance(name, str) else name for name in countries]
    if not all(is_country_name(name) for name in countries):
        _fail("invalid country name")
    normalized = {normalize(name) for name in countries}
    if len(normalized) != len(countries):
        _fail("duplicate country name")
    fields = request.get("fields")
    if (not isinstance(fields, list) or not 1 <= len(fields) <= 20
            or not all(isinstance(field, str) and FIELD.fullmatch(field) for field in fields)
            or len(fields) != len(set(fields))):
        _fail("fields must contain unique field identifiers")
    result = {"protocol_version": VERSION, "request_id": request_id,
              "operation": "lookup", "fields": fields}
    result["countries" if is_batch else "country"] = countries if is_batch else countries[0]
    return result


def normalize(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def envelope(request_id, status, *, operation="lookup", requested_country=None,
             canonical_country=None, entity_scope=None, facts=None, provenance=None,
             warnings=None, candidates=None):
    return {"protocol_version": VERSION, "request_id": request_id, "agent_id": AGENT_ID,
            "operation": operation, "requested_country": requested_country,
            "canonical_country": canonical_country, "entity_scope": entity_scope,
            "status": status, "facts": facts or {}, "provenance": provenance or [],
            "warnings": warnings or [], "candidates": candidates or []}


def _strings(obj):
    return isinstance(obj, list) and all(isinstance(item, str) and item for item in obj)


def _source(obj):
    return (isinstance(obj, dict) and set(obj) == SOURCE_KEYS
            and obj["graph"] == "kg-a/graphify-out/graph.json"
            and obj["workbook"] == "countries.xlsx"
            and obj["sheet"] in ("Info", "Area", "Population")
            and type(obj["row"]) is int and obj["row"] >= 2
            and obj["source_url"] in (
                "https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_population",
                "https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_area",
                "https://en.wikipedia.org/wiki/List_of_sovereign_states_and_dependent_territories_by_continent",
                "https://en.wikipedia.org/wiki/List_of_national_capitals",
            )
            and type(obj["source_row"]) is int and obj["source_row"] >= 2
            and isinstance(obj["retrieved"], str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", obj["retrieved"]) is not None)


def _fact(field, fact):
    if (not isinstance(field, str) or not FIELD.fullmatch(field)
            or not isinstance(fact, dict) or set(fact) != {"value", "unit", "reference_date", "source"}):
        return False
    value = fact["value"]
    if value is None:
        return (fact["unit"] == UNITS.get(field) and fact["reference_date"] is None
                and fact["source"] is None)
    if field not in FIELDS or fact["unit"] != UNITS[field] or not _source(fact["source"]):
        return False
    if field == "population":
        return type(value) is int and value >= 0 and isinstance(fact["reference_date"], str) and bool(fact["reference_date"])
    if field == "population_reference_date":
        return isinstance(value, str) and bool(value) and fact["reference_date"] == value
    if fact["reference_date"] is not None:
        return False
    if field == "area_km2":
        return type(value) in (int, float) and 0 <= value and (type(value) is int or math.isfinite(value))
    return isinstance(value, str) and bool(value)


def _validate_envelope(value):
    if not isinstance(value, dict) or set(value) not in (RESPONSE_KEYS, RESPONSE_KEYS | {"results"}):
        _fail("invalid response keys")
    if (value["protocol_version"] != VERSION or value["agent_id"] != AGENT_ID
            or not isinstance(value["status"], str) or value["status"] not in STATUSES
            or value["operation"] not in ("lookup", "pong")):
        _fail("invalid response identity, status or operation")
    if value["request_id"] is None:
        if value["status"] != "invalid_request":
            _fail("response requires a valid request ID")
    elif correlation(value) is None:
        _fail("invalid response request ID")
    for key in ("requested_country", "canonical_country"):
        if value[key] is not None and not is_country_name(value[key]):
            _fail("invalid response country")
    if value["entity_scope"] is not None and (
        not isinstance(value["entity_scope"], str) or value["entity_scope"] not in SCOPES
    ):
        _fail("invalid response scope")
    if (not _strings(value["warnings"]) or not _strings(value["candidates"])
            or not all(is_country_name(candidate) for candidate in value["candidates"])
            or not isinstance(value["provenance"], list)
            or not all(_source(source) for source in value["provenance"])
            or not isinstance(value["facts"], dict)
            or not all(_fact(field, fact) for field, fact in value["facts"].items())):
        _fail("invalid response facts or provenance")
    expected_sources = []
    for fact in value["facts"].values():
        if fact["source"] is not None and fact["source"] not in expected_sources:
            expected_sources.append(fact["source"])
    if (len(value["provenance"]) != len(expected_sources)
            or any(source not in value["provenance"] for source in expected_sources)):
        _fail("response provenance does not match its facts")
    if (value["canonical_country"] is None) != (value["entity_scope"] is None):
        _fail("canonical country and scope must be present together")
    if ("results" in value or value["operation"] == "pong") and any(
        value[key] for key in ("facts", "provenance", "requested_country", "canonical_country", "candidates")
    ):
        _fail("unexpected fields in aggregate response or PONG")
    if value["operation"] == "pong" and (value["status"] != "ok" or "results" in value):
        _fail("invalid PONG")
    if value["status"] in {"not_found", "ambiguous", "invalid_request", "error"} and (
        value["canonical_country"] is not None or any(fact["value"] is not None for fact in value["facts"].values())
    ):
        _fail("failed lookup included facts")
    if value["status"] == "ambiguous" and len(set(value["candidates"])) < 2:
        _fail("ambiguous lookup requires distinct candidates")
    if value["status"] != "ambiguous" and value["candidates"]:
        _fail("unexpected ambiguity candidates")
    if "results" not in value and value["operation"] == "lookup" and value["status"] in {"ok", "partial"}:
        if value["canonical_country"] is None or value["requested_country"] is None or not value["facts"]:
            _fail("successful lookup requires facts and identity")
        has_missing = any(fact["value"] is None for fact in value["facts"].values())
        if has_missing != (value["status"] == "partial"):
            _fail("lookup status disagrees with availability")


def validate_response(value, request=None):
    _validate_envelope(value)
    if request is not None and value["request_id"] != request["request_id"]:
        _fail("response request ID does not match")
    if "results" in value:
        results = value["results"]
        if not isinstance(results, list) or not 1 <= len(results) <= MAX_BATCH:
            _fail("invalid batch results")
        if request is not None and ("countries" not in request or len(results) != len(request["countries"])):
            _fail("response does not match requested batch shape")
        for index, result in enumerate(results):
            if not isinstance(result, dict) or "results" in result or result.get("operation") != "lookup":
                _fail("invalid batch child")
            child_request = None
            if request is not None:
                child_request = {**request, "country": request["countries"][index]}
                del child_request["countries"]
            validate_response(result, child_request)
            if result["request_id"] != value["request_id"] or result["requested_country"] is None:
                _fail("uncorrelated batch child")
        statuses = {result["status"] for result in results}
        expected_status = next(iter(statuses)) if len(statuses) == 1 and "ambiguous" not in statuses else "partial"
        if value["status"] != expected_status:
            _fail("invalid batch status")
    elif request is not None:
        if request["operation"] == "ping":
            if value["operation"] != "pong":
                _fail("ping requires PONG")
        elif value["status"] != "error" or value["requested_country"] is not None:
            if value["operation"] != "lookup" or value["requested_country"] != request.get("country") or "countries" in request:
                _fail("response country does not match")
            if set(value["facts"]) != set(request["fields"]):
                _fail("response fields do not match")
    return value
