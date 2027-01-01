from functools import wraps


def once(name):
    """Make a function safe to send twice: the same request_id gives the first result again.

    A call that raised is not remembered, so it can be tried again.
    """
    def wrap(fn):
        @wraps(fn)
        def inner(app, *args, request_id, **kwargs):
            key = f"{name}:{request_id}"
            seen = app.store.find("request", key)
            if seen:
                return seen["result"]
            result = fn(app, *args, **kwargs)
            app.store.put("request", {"id": key, "result": result})
            return result
        return inner
    return wrap
