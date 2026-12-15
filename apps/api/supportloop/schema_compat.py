"""Preserve the published validation schema across the framework security update.

The app's RequestValidationError handler returns a fixed sanitized message and
never echoes upstream input/context. Keep those new optional framework fields
out of our existing documented ValidationError shape; all other schema drift
is still rejected by the contract guard.
"""


def preserve_validation_schema(app):
    generate = app.openapi

    def compatible_openapi():
        schema = generate()
        validation = (
            schema.get("components", {}).get("schemas", {}).get("ValidationError", {})
        )
        properties = validation.get("properties", {})
        for field in ("input", "ctx"):
            if field not in validation.get("required", []):
                properties.pop(field, None)
        return schema

    app.openapi = compatible_openapi
