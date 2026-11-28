from dataclasses import dataclass, field
from decimal import Decimal

from ..models import Material, Stock
from ..repositories import catalogo_repository, reporte_repository


@dataclass
class Existencias:
    material: Material
    unidad_base: str | None
    por_almacen: dict[int, Stock] = field(default_factory=dict)

    @property
    def cantidad(self):
        return sum((stock.cantidad for stock in self.por_almacen.values()), Decimal(0))

    @property
    def stock_bajo(self):
        minimo = self.material.stock_minimo
        return minimo is not None and self.cantidad <= minimo


def agrupar_existencias(filas):
    productos = {}
    for material, unidad, stock in filas:
        if material.id_material not in productos:
            productos[material.id_material] = Existencias(material, unidad)
        if stock is not None:
            productos[material.id_material].por_almacen[stock.id_almacen] = stock
    return productos.values()


class InventarioService:
    def consultar(self, q="", categoria="", stock_bajo=False):
        almacenes = catalogo_repository.listar_almacenes()
        productos = agrupar_existencias(reporte_repository.existencias(q, categoria))
        filas = []
        for grupo in productos:
            es_bajo = grupo.stock_bajo
            if stock_bajo and not es_bajo:
                continue
            material = grupo.material
            filas.append({
                "id_material": material.id_material,
                "sku": material.sku,
                "nombre": material.nombre,
                "categoria": material.categoria,
                "unidad_base": grupo.unidad_base,
                "stock_minimo": format(material.stock_minimo, ".2f")
                if material.stock_minimo is not None else None,
                "stock_total": format(grupo.cantidad, ".2f"),
                "stock_bajo": es_bajo,
                "almacenes": [
                    {
                        "id_almacen": almacen.id_almacen,
                        "nombre": almacen.nombre,
                        "cantidad": format(almacen.consultar_stock(grupo.por_almacen), ".2f"),
                    }
                    for almacen in almacenes
                ],
            })
        return filas
