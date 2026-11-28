from sqlalchemy import exists, func, literal, or_, select, text

from ..extensions import db
from ..models import Almacen, ConversionUnidad, FrenteObra, Material, Movimiento
from ..models import Proveedor, Stock, UnidadMedida


def normalizado(valor):
    return func.unaccent(func.lower(valor))


def listar_frentes(activos):
    consulta = select(FrenteObra).order_by(FrenteObra.nombre, FrenteObra.id_frente)
    if activos:
        consulta = consulta.where(FrenteObra.activo.is_(True))
    return db.session.scalars(consulta).all()


def bloquear_frentes():
    db.session.execute(text("LOCK TABLE frente_obra IN SHARE ROW EXCLUSIVE MODE"))


def frente_con_nombre(nombre, excepto):
    consulta = select(FrenteObra.id_frente).where(
        func.lower(func.btrim(FrenteObra.nombre)) == nombre.lower()
    )
    if excepto is not None:
        consulta = consulta.where(FrenteObra.id_frente != excepto)
    return db.session.scalar(select(consulta.exists()))


def listar_proveedores(q):
    consulta = select(Proveedor).order_by(Proveedor.razon_social, Proveedor.id_proveedor)
    if q:
        termino = normalizado(literal(q))
        consulta = consulta.where(or_(
            func.strpos(normalizado(Proveedor.razon_social), termino) > 0,
            Proveedor.ruc.contains(q, autoescape=True),
        ))
    return db.session.scalars(consulta).all()


def consulta_materiales(q, categoria):
    consulta = select(Material).order_by(Material.nombre, Material.id_material)
    if q:
        termino = normalizado(literal(q))
        consulta = consulta.where(or_(
            func.strpos(normalizado(Material.nombre), termino) > 0,
            func.strpos(normalizado(Material.sku), termino) > 0,
        ))
    if categoria:
        consulta = consulta.where(normalizado(Material.categoria) == normalizado(literal(categoria)))
    return consulta


def listar_materiales(q, categoria):
    return db.session.scalars(consulta_materiales(q, categoria)).all()


def bloquear_materiales():
    db.session.execute(text("LOCK TABLE material IN SHARE ROW EXCLUSIVE MODE"))


def material_con_sku(sku, excepto):
    consulta = select(Material.id_material).where(Material.sku == sku)
    if excepto is not None:
        consulta = consulta.where(Material.id_material != excepto)
    return db.session.scalar(select(consulta.exists()))


def materiales_similares(nombre, umbral, excepto):
    similitud = func.similarity(normalizado(Material.nombre), normalizado(literal(nombre)))
    consulta = select(Material).where(similitud >= umbral)
    if excepto is not None:
        consulta = consulta.where(Material.id_material != excepto)
    return db.session.scalars(
        consulta.order_by(similitud.desc(), Material.id_material)
    ).all()


def unidad_base_en_uso(id_material):
    return db.session.scalar(select(or_(
        exists().where(ConversionUnidad.id_material == id_material),
        exists().where(Movimiento.id_material == id_material),
        exists().where(Stock.id_material == id_material, Stock.cantidad != 0),
    )))


def listar_conversiones(id_material):
    return db.session.scalars(
        select(ConversionUnidad)
        .where(ConversionUnidad.id_material == id_material)
        .order_by(ConversionUnidad.id_unidad_origen)
    ).all()


def conversion_por_unidad(id_material, id_unidad):
    return db.session.scalar(select(ConversionUnidad).where(
        ConversionUnidad.id_material == id_material,
        ConversionUnidad.id_unidad_origen == id_unidad,
    ))


def listar_unidades():
    return db.session.scalars(select(UnidadMedida).order_by(UnidadMedida.nombre)).all()


def listar_almacenes():
    return db.session.scalars(select(Almacen).order_by(Almacen.nombre, Almacen.id_almacen)).all()
