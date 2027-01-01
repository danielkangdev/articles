from copy import deepcopy

from .errors import DepotError


class Store:
    """Documents by kind and id. What you get is a copy, so changes need a put()."""

    def __init__(self):
        self._data = {}
        self._next = {}

    def new_id(self, kind):
        self._next[kind] = self._next.get(kind, 0) + 1
        return f"{kind[0].upper()}{self._next[kind]:05d}"

    def find(self, kind, id):
        return deepcopy(self._data.get(kind, {}).get(id))

    def get(self, kind, id):
        doc = self.find(kind, id)
        if doc is None:
            raise DepotError("not_found", kind=kind, id=id)
        return doc

    def all(self, kind):
        return [deepcopy(d) for _, d in sorted(self._data.get(kind, {}).items())]

    def put(self, kind, doc):
        """Save a document. Fails if someone else saved it after you read it."""
        old = self._data.get(kind, {}).get(doc["id"])
        if (old or {}).get("version", 0) != doc.get("version", 0):
            raise DepotError("conflict", kind=kind, id=doc["id"])
        doc["version"] = doc.get("version", 0) + 1
        self._data.setdefault(kind, {})[doc["id"]] = deepcopy(doc)
        return doc
