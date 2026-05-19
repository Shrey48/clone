class OperatorContractError(Exception):
    """Raised when an operator's arity or I/O contract is violated."""

class DuplicateBranchNameError(OperatorContractError):
    """Raised when branch names are not unique in brn."""
