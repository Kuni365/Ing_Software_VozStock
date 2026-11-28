from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

from ..extensions import db
from ..models import Almacen, ConversionUnidad, FrenteObra, Material, Proveedor, Stock, UnidadMedida
from . import catalogo_repository as catalogo


PROVEEDORES_DEMO = [
    {"ruc": "20999990119", "razon_social": "Suministros de Obra Demo S.A.C."},
    {"ruc": "20999990127", "razon_social": "Ferretería Central Demo S.A.C."},
    {"ruc": "20999990135", "razon_social": "Distribuidora Técnica Demo S.A.C."},
]
PRODUCTOS_DEMO = [
    ("CEM-SOL-425", "Cemento Sol 42.5 kg", "Sol", "Construcción", "bolsa", None),
    ("CAB-THW14", "Cable THW 14 AWG", None, "Electricidad", "metro", ("rollo", Decimal(100))),
]


def sembrar_catalogo(id_administrador):
    # Almacén y frente no tienen claves únicas por nombre en el esquema aprobado.
    db.session.execute(text("LOCK TABLE almacen IN SHARE ROW EXCLUSIVE MODE"))
    id_almacen = db.session.scalar(
        select(Almacen.id_almacen)
        .where(Almacen.nombre == "Almacén principal")
        .order_by(Almacen.id_almacen)
        .limit(1)
    )
    if id_almacen is None:
        id_almacen = db.session.scalar(
            insert(Almacen).values(nombre="Almacén principal").returning(Almacen.id_almacen)
        )

    catalogo.bloquear_frentes()
    for nombre in ("Frente A", "Frente B"):
        if not catalogo.frente_con_nombre(nombre, excepto=None):
            db.session.execute(insert(FrenteObra).values(nombre=nombre))

    db.session.execute(
        insert(Proveedor)
        .values(PROVEEDORES_DEMO)
        .on_conflict_do_nothing(index_elements=[Proveedor.ruc])
    )

    catalogo.bloquear_materiales()
    unidades = dict(db.session.execute(select(UnidadMedida.nombre, UnidadMedida.id_unidad)).all())
    for sku, nombre, marca, categoria, unidad_base, conversion in PRODUCTOS_DEMO:
        _sembrar_producto(
            {
                "sku": sku,
                "nombre": nombre,
                "marca": marca,
                "categoria": categoria,
                "stock_minimo": Decimal(0),
                "id_usuario_registro": id_administrador,
                "id_unidad_base": unidades[unidad_base],
            },
            id_almacen,
            unidades,
            conversion,
        )


def _sembrar_producto(datos, id_almacen, unidades, conversion):
    id_material = db.session.scalar(
        insert(Material).values(datos)
        .on_conflict_do_nothing(index_elements=[Material.sku])
        .returning(Material.id_material)
    )
    if id_material is None:
        return

    db.session.execute(insert(Stock).values(
        id_material=id_material, id_almacen=id_almacen, cantidad=Decimal(0)
    ))
    if conversion is not None:
        unidad_origen, factor = conversion
        db.session.execute(insert(ConversionUnidad).values(
            id_material=id_material, id_unidad_origen=unidades[unidad_origen], factor=factor
        ))
