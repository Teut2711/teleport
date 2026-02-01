from fastapi import HTTPException, status


class OptimizationException(HTTPException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )


class NoFeasibleSolutionException(OptimizationException):
    def __init__(self):
        super().__init__("No feasible solution found within truck constraints")


class OptimizationTimeoutException(OptimizationException):
    def __init__(self):
        super().__init__("Optimization computation timed out")


class CacheException(OptimizationException):
    def __init__(self, detail: str):
        super().__init__(f"Cache error: {detail}")
