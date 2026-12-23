"""
Convert a Postman 2.1 collection into request actions.

Taken over are folders (as tags), path and query parameters, headers, raw, form, multipart and GraphQL bodies,
basic, bearer, API key and OAuth 2.0 authorization (a request's own, else its folder's, else the collection's) and
the status a test script expects. Postman writes variables as ``{{name}}`` too, so they stay as they are.

What an action cannot hold, such as a script or a file to upload, is listed in :attr:`ImportedActions.notes`.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from je_api_testka.data.template_render import placeholder_roots
from je_api_testka.utils.executor.request_action import build_request_action

_EXPECTED_STATUS = re.compile(r"\.to\.have\.status\(\s*(\d{3})\s*\)")
_PATH_VARIABLE = re.compile(r"/:([\w\-]+)")
_DYNAMIC_VARIABLE = re.compile(r"\{\{\$(\w+)\}\}")
_DEFAULT_SCHEME: str = "http://"


@dataclass
class ImportedActions:
    """
    :param actions: one request action per request.
    :param variables: the collection's own variables, ready to be saved as an environment profile.
    :param notes: what was left out, one line each.
    """

    actions: List[list] = field(default_factory=list)
    variables: Dict[str, Any] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)

    @property
    def unset_variables(self) -> List[str]:
        """The variables the actions use and the collection does not set."""
        return sorted(placeholder_roots(self.actions) - set(self.variables))


def _enabled(entries: Any) -> List[Mapping[str, Any]]:
    return [entry for entry in entries or [] if isinstance(entry, dict) and "key" in entry
            and not entry.get("disabled")]


def _pairs(entries: Any) -> Dict[str, Any]:
    return {entry["key"]: entry.get("value") or "" for entry in _enabled(entries)}


def _parsed(text: str) -> Any:
    try:
        return json.loads(text)
    except ValueError:
        return text


class _Converter:
    """Walks the folders of one collection."""

    def __init__(self) -> None:
        self.result = ImportedActions()

    def walk(self, items: Iterable[Any], auth: Optional[dict], folders: Tuple[str, ...] = ()) -> None:
        """Convert ``items``; ``auth`` is what the folders around them say."""
        for entry in items or []:
            if not isinstance(entry, dict):
                continue
            if "item" in entry:
                self.walk(entry["item"], entry.get("auth") or auth, (*folders, str(entry.get("name") or "folder")))
            elif "request" in entry:
                self._request(entry, auth, folders)

    def _note(self, entry: Mapping[str, Any], text: str) -> None:
        self.result.notes.append(f"{entry.get('name') or 'a request'}: {text}")

    def _request(self, entry: Mapping[str, Any], auth: Optional[dict], folders: Tuple[str, ...]) -> None:
        request = entry["request"]
        if isinstance(request, str):  # short for a GET of this URL
            request = {"url": request}
        url = self._url(request.get("url"))
        if not url:
            self._note(entry, "has no URL and was left out")
            return
        options: Dict[str, Any] = {"headers": _pairs(request.get("header"))}
        options.update(self._body(entry, request.get("body") or {}))
        self._authorize(entry, request.get("auth") or auth or {}, options)
        status = self._expected_status(entry)
        if status is not None:
            options["result_check_dict"] = {"status_code": status}
        if folders:
            options["tags"] = list(folders)
        action = build_request_action(str(request.get("method") or "GET"), url, headers=options.pop("headers"),
                                      body=options.pop("body", None), **options)
        for name in sorted(set(_DYNAMIC_VARIABLE.findall(json.dumps(action)))):
            self._note(entry, f"{{{{${name}}}}} is made up by Postman; set a variable of your own instead")
        self.result.actions.append(action)

    @staticmethod
    def _url(field_value: Any) -> str:
        parts = field_value if isinstance(field_value, dict) else {"raw": field_value}
        url = str(parts.get("raw") or "").strip()
        values = _pairs(parts.get("variable"))
        url = _PATH_VARIABLE.sub(lambda match: f"/{values.get(match.group(1)) or match.group(0)[1:]}", url)
        return url if not url or "://" in url or url.startswith("{{") else f"{_DEFAULT_SCHEME}{url}"

    def _body(self, entry: Mapping[str, Any], body: Mapping[str, Any]) -> Dict[str, Any]:
        mode = body.get("mode")
        content = body.get(mode) if mode and not body.get("disabled") else None
        if not content:
            return {}
        if mode == "raw":
            return {"body": _parsed(content)}
        if mode == "urlencoded":
            return {"data": _pairs(content)}
        if mode == "graphql":
            variables = content.get("variables") or None
            query = {"query": content.get("query") or ""}
            return {"body": query if variables is None else {
                **query, "variables": _parsed(variables) if isinstance(variables, str) else variables}}
        if mode == "formdata":
            return {"files": self._parts(entry, content)}
        self._note(entry, f"its {mode} body was left out")
        return {}

    def _parts(self, entry: Mapping[str, Any], content: Any) -> Dict[str, list]:
        """The text parts of a multipart body; requests sends one without a file name as plain text."""
        files = [part["key"] for part in _enabled(content) if part.get("type") == "file"]
        if files:
            self._note(entry, f"the files to upload were left out: {', '.join(files)}")
        return {part["key"]: [None, part.get("value") or ""] for part in _enabled(content)
                if part.get("type") != "file"}

    def _authorize(self, entry: Mapping[str, Any], auth: Mapping[str, Any], options: Dict[str, Any]) -> None:
        kind = auth.get("type")
        settings = auth.get(kind) if kind else None
        # Collections before 2.1 hold an object here, later ones a list of pairs.
        values = settings if isinstance(settings, dict) else _pairs(settings)
        if kind in (None, "noauth"):
            return
        token = values.get("token") if kind == "bearer" else values.get("accessToken")
        if kind == "basic":
            options["auth"] = [values.get("username") or "", values.get("password") or ""]
        elif kind == "apikey" and values.get("key"):
            place = "params" if values.get("in") == "query" else "headers"
            options[place] = {**options.get(place, {}), values["key"]: values.get("value") or ""}
        elif kind in ("bearer", "oauth2") and token:
            options["headers"]["Authorization"] = f"Bearer {token}"
        else:
            self._note(entry, f"its {kind} authorization was left out")

    def _expected_status(self, entry: Mapping[str, Any]) -> Optional[int]:
        """The status a test script asks for; the rest of the scripts cannot be converted."""
        status = None
        for event in entry.get("event") or []:
            lines = (event.get("script") or {}).get("exec") or []
            script = lines if isinstance(lines, str) else "\n".join(map(str, lines))
            if not script.strip():
                continue
            match = _EXPECTED_STATUS.search(script)
            if event.get("listen") == "test" and match:
                status = int(match.group(1))
            else:
                self._note(entry, f"its {event.get('listen')} script was left out")
        return status


def import_collection(collection: Mapping[str, Any]) -> ImportedActions:
    """Convert a Postman 2.1 collection; the result says what could not be taken over."""
    converter = _Converter()
    converter.walk(collection.get("item") or [], collection.get("auth"))
    converter.result.variables = _pairs(collection.get("variable"))
    return converter.result
