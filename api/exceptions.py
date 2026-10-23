class PlannerError(Exception):
    code = "PLANNER_ERROR"
    http_status = 400

    def __init__(self, message:str):
        super().__init__(message)
        self.message = message

    def __str__(self) -> str:
        return self.message


class ValidationError(PlannerError):
    code = "VALIDATION_ERROR"
    http_status = 400


class NotFoundError(PlannerError):
    code = "NOT_FOUND"
    http_status = 404

class DuplicateError(PlannerError):
    code = "DUPLICATE"
    http_status = 409

class InvalidStateError(PlannerError):
    code = "INVALID_STATE"
    http_status = 409 

