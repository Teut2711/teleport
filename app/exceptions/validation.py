from fastapi import HTTPException, status


class ValidationException(HTTPException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail
        )


class InvalidTruckCapacityException(ValidationException):
    def __init__(self):
        super().__init__("Truck capacity must be greater than zero")


class InvalidOrderDataException(ValidationException):
    def __init__(self, order_id: str, field: str):
        super().__init__(f"Invalid {field} for order {order_id}")


class IncompatibleRoutesException(ValidationException):
    def __init__(self):
        super().__init__("Orders must have compatible routes (same origin-destination)")


class MultipleHazmatException(ValidationException):
    def __init__(self):
        super().__init__("Only one hazmat order allowed per truck")


class TooManyOrdersException(ValidationException):
    def __init__(self, max_orders: int):
        super().__init__(f"Maximum {max_orders} orders allowed per request")
