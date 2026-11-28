from dataclasses import dataclass
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from unicodedata import combining, normalize

from ..repositories import reporte_repository
from .inventario_service import agrupar_existencias


CENTESIMA = Decimal("0.01")


def clave_categoria(nombre):
    if nombre is None:
        return None
    return "".join(letra for letra in normalize("NFKD", nombre.casefold()) if not combining(letra))


def soles(valor):
    return format(valor.quantize(CENTESIMA, rounding=ROUND_HALF_UP), "f")


@dataclass
class ValorCategoria:
    nombre: str | None
    valor: Decimal = Decimal(0)
    productos_con_stock: int = 0
    productos_stock_bajo: int = 0

    def agregar(self, grupo):
        self.valor += sum((stock.calcular_valor() for stock in grupo.por_almacen.values()), Decimal(0))
        self.productos_con_stock += grupo.cantidad > 0
        self.productos_stock_bajo += grupo.stock_bajo


def participaciones(categorias, total):
    puntos = dict.fromkeys(categorias, Decimal(0))
    if total <= 0:
        return puntos

    # Reparte las centésimas restantes por residuo para que el total visible sea 100 %.
    exactos = {clave: grupo.valor / total * 10000 for clave, grupo in categorias.items()}
    puntos = {clave: valor.to_integral_value(rounding=ROUND_FLOOR) for clave, valor in exactos.items()}
    sobrantes = int(10000 - sum(puntos.values()))
    prioridad = sorted(exactos, key=lambda clave: (-(exactos[clave] - puntos[clave]), clave or ""))
    for clave in prioridad[:sobrantes]:
        puntos[clave] += 1
    return {clave: cantidad / 100 for clave, cantidad in puntos.items()}


class ValorizacionService:
    def consultar(self, categoria=""):
        categorias = {}
        for grupo in agrupar_existencias(reporte_repository.existencias()):
            nombre = grupo.material.categoria
            clave = clave_categoria(nombre)
            if clave not in categorias:
                categorias[clave] = ValorCategoria(nombre)
            categorias[clave].agregar(grupo)

        total = sum((grupo.valor for grupo in categorias.values()), Decimal(0))
        pesos = participaciones(categorias, total)
        filtro = clave_categoria(categoria) if categoria else None
        elegidas = [(clave, grupo) for clave, grupo in categorias.items() if not categoria or clave == filtro]
        elegidas.sort(key=lambda par: (-par[1].valor, par[0] or ""))
        return {
            "valor_total": soles(total),
            "valor_filtrado": soles(sum((grupo.valor for _, grupo in elegidas), Decimal(0))),
            "participacion_filtrada": format(sum((pesos[clave] for clave, _ in elegidas), Decimal(0)), ".2f"),
            "productos_con_stock": sum(grupo.productos_con_stock for _, grupo in elegidas),
            "productos_stock_bajo": sum(grupo.productos_stock_bajo for _, grupo in elegidas),
            "categorias_disponibles": sorted(
                (grupo.nombre for grupo in categorias.values() if grupo.nombre is not None),
                key=clave_categoria,
            ),
            "categorias": [
                {
                    "categoria": grupo.nombre,
                    "valor": soles(grupo.valor),
                    "participacion": format(pesos[clave], ".2f"),
                }
                for clave, grupo in elegidas
            ],
        }
