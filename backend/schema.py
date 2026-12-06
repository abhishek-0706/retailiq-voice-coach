"""Keep API schemas small; enforce all domain constraints with Pydantic locally."""
def api_schema(model):
    def clean(value):
        if isinstance(value,list):return [clean(v) for v in value]
        if isinstance(value,dict):
            return {k:clean(v) for k,v in value.items() if k not in {"minLength","maxLength","minItems","maxItems","minimum","maximum","pattern","default","title"}}
        return value
    return clean(model.model_json_schema())
