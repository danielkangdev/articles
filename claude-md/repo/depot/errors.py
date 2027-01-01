# Every code the clients know, with the HTTP status the gateway sends for it.
CODES = {
    "bad_request": 400,
    "not_found": 404,
    "conflict": 409,
    "out_of_stock": 409,
    "not_payable": 409,
    "not_shippable": 409,
    "not_cancellable": 409,
    "over_limit": 409,
    "counting": 409,
    "wrong_warehouse": 409,
}


class DepotError(Exception):
    def __init__(self, code, **detail):
        if code not in CODES:
            raise KeyError(f"unknown error code {code!r}, add it to CODES")
        super().__init__(code)
        self.code, self.detail = code, detail
