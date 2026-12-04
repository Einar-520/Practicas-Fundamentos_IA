"""Estado de la base en Atlas: colecciones, carga masiva de 100,000 empleados, índices y espacio."""
from __future__ import annotations

import json

from .. import config as cfg
from .. import indices
from ..db import uso_cluster_mb


def estado(db) -> dict:
    colecciones = {nombre: db[nombre].estimated_document_count() for nombre in ("empleados", "asistencias", "permisos")}
    carga = db.empleados.count_documents({"lote": cfg.LOTE_CARGA})
    ejemplo = db.empleados.find_one({"lote": cfg.LOTE_CARGA}, {"_id": 0})
    existentes = {nombre: set(db[nombre].index_information()) for nombre in colecciones}
    lista_indices = [{"coleccion": c, "nombre": n, "campos": campos, "creado": n in existentes.get(c, set())}
                     for c, n, campos in indices.descripcion()]
    try:
        version = str(db.client.server_info().get("version") or "").split("-")[0] or None   # 8.0.39-patch-… → 8.0.39
        espacio = uso_cluster_mb(db.client)
    except Exception:                       # mongomock no tiene server_info completo ni dbStats
        version, espacio = None, None
    return {"base": db.name, "colecciones": colecciones, "carga": carga, "lote": cfg.LOTE_CARGA, "ejemplo": ejemplo,
            "ejemplo_json": json.dumps(ejemplo, indent=2, ensure_ascii=False) if ejemplo else "",
            "demo": {n: db[n].count_documents({"lote": cfg.LOTE_DEMO}) for n in ("asistencias", "permisos")},
            "indices": lista_indices, "faltan_indices": sum(not i["creado"] for i in lista_indices),
            "version": version, "espacio_mb": espacio, "limite_mb": 512}
