class SecureDocException(Exception):
    pass

class EntityNotFound(SecureDocException):
    def __init__(self, entity: str):
        self.message = f"{entity} not found"

class PermissionDenied(SecureDocException):
    def __init__(self, detail: str = "Permission denied"):
        self.message = detail

class BusinessRuleViolation(SecureDocException):
    def __init__(self, detail: str):
        self.message = detail