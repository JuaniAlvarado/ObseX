"""Validación mínima de JSON Schema (sin instalar nada): type, enum, required, properties,
additionalProperties=false, items, maxItems, maxLength. Alcanza para el esquema de observaciones."""


def _tipo_ok(nombre, v):
    if nombre == "string":
        return isinstance(v, str)
    if nombre == "boolean":
        return isinstance(v, bool)
    if nombre == "array":
        return isinstance(v, list)
    if nombre == "object":
        return isinstance(v, dict)
    if nombre == "null":
        return v is None
    if nombre == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if nombre == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return True


def validar(esq, v, ruta="$"):
    """Devuelve la lista de errores (vacía si cumple)."""
    errs = []
    t = esq.get("type")
    if t is not None:
        tipos = t if isinstance(t, list) else [t]
        if not any(_tipo_ok(x, v) for x in tipos):
            return [f"{ruta}: es {type(v).__name__} y se esperaba {tipos}"]
    if "enum" in esq and v not in esq["enum"]:
        errs.append(f"{ruta}: '{v}' no está entre {esq['enum']}")
    if isinstance(v, str) and "maxLength" in esq and len(v) > esq["maxLength"]:
        errs.append(f"{ruta}: tiene {len(v)} caracteres y el máximo es {esq['maxLength']}")
    if isinstance(v, dict):
        for k in esq.get("required", []):
            if k not in v:
                errs.append(f"{ruta}.{k}: falta")
        props = esq.get("properties", {})
        if esq.get("additionalProperties") is False:
            for k in v:
                if k not in props:
                    errs.append(f"{ruta}.{k}: campo no permitido")
        for k, sub in props.items():
            if k in v:
                errs += validar(sub, v[k], f"{ruta}.{k}")
    if isinstance(v, list):
        if "maxItems" in esq and len(v) > esq["maxItems"]:
            errs.append(f"{ruta}: {len(v)} elementos y el máximo es {esq['maxItems']}")
        if "items" in esq:
            for i, x in enumerate(v):
                errs += validar(esq["items"], x, f"{ruta}[{i}]")
    return errs
