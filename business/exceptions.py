from domain.exceptions import ViajesAventuraError


class NotFoundError(ViajesAventuraError):
    pass


class DuplicateError(ViajesAventuraError):
    pass


class PermissionDeniedError(ViajesAventuraError):
    pass


class AuthenticationError(ViajesAventuraError):
    pass


class AccountLockedError(AuthenticationError):
    pass


class BusinessRuleError(ViajesAventuraError):
    pass


class NoSlotsError(BusinessRuleError):
    pass
