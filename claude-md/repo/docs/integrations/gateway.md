# The gateway

The web shop and the tills talk to us through the gateway. When the network is slow it sends the same request again, with the same `request_id`, sometimes minutes later.

Clients look at the error code and show a text for it. A new code goes into `errors.CODES` with its status. When a business rule says no, the status is 409. When the request makes no sense, it is `bad_request`.
