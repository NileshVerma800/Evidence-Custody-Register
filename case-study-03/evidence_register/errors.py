class RegisterError(Exception):
    pass


class ValidationError(RegisterError):
    pass


class DuplicateError(RegisterError):
    pass


class NotFoundError(RegisterError):
    pass


class StorageError(RegisterError):
    pass


class EvidenceFileError(RegisterError):
    pass
