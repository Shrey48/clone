from Code.Assets.Resources.Schemas.audit_request import AuditRequest

def validate_request(request_dict):
    AuditRequest(**request_dict)  # raises if invalid
    return True

def ensure_schema(*args, **kwargs):
    return True
