"""Pruebas de autenticacion y reglas de usuario."""

import pytest

from app.exceptions import (
    CredencialesInvalidasError,
    ReglaNegocioError,
    UsuarioInactivoError,
    ValorDuplicadoError,
)
from app.models.enums import RolUsuario
from app.schemas.auth import SolicitudLogin
from app.schemas.usuario import UsuarioActualizar, UsuarioCrear
from app.security import hashear_password, verificar_password
from app.services.servicio_auth import ServicioAuth


def test_el_hash_nunca_expone_la_contrasena():
    hash_generado = hashear_password("Secreta123!")

    assert hash_generado != "Secreta123!"
    assert verificar_password("Secreta123!", hash_generado)
    assert not verificar_password("Equivocada", hash_generado)


def test_dos_hashes_de_la_misma_clave_son_distintos():
    """bcrypt usa una sal aleatoria por hash."""
    assert hashear_password("Igual123!") != hashear_password("Igual123!")


def test_login_correcto(db, admin):
    usuario = ServicioAuth(db).autenticar(
        SolicitudLogin(username="admin", password="Admin123!")
    )

    assert usuario.id == admin.id
    assert usuario.es_admin


def test_login_no_distingue_mayusculas_en_el_usuario(db, admin):
    usuario = ServicioAuth(db).autenticar(
        SolicitudLogin(username="ADMIN", password="Admin123!")
    )
    assert usuario.id == admin.id


def test_password_incorrecto_falla(db, admin):
    with pytest.raises(CredencialesInvalidasError):
        ServicioAuth(db).autenticar(
            SolicitudLogin(username="admin", password="Equivocada")
        )


def test_usuario_inexistente_falla(db):
    with pytest.raises(CredencialesInvalidasError):
        ServicioAuth(db).autenticar(
            SolicitudLogin(username="fantasma", password="Cualquiera")
        )


def test_usuario_inactivo_no_puede_ingresar(db, vendedor):
    vendedor.activo = False
    db.commit()

    with pytest.raises(UsuarioInactivoError):
        ServicioAuth(db).autenticar(
            SolicitudLogin(username="vendedor", password="Vendedor123!")
        )


def test_no_se_admiten_usuarios_duplicados(db, admin):
    datos = UsuarioCrear(
        username="admin",
        email="otro@tienda.pe",
        nombre_completo="Otro Administrador",
        password="Password123!",
        rol=RolUsuario.ADMIN,
    )

    with pytest.raises(ValorDuplicadoError):
        ServicioAuth(db).crear_usuario(datos)


def test_no_se_admiten_correos_duplicados(db, admin):
    datos = UsuarioCrear(
        username="otro",
        email="admin@tienda.pe",
        nombre_completo="Otro Usuario",
        password="Password123!",
    )

    with pytest.raises(ValorDuplicadoError):
        ServicioAuth(db).crear_usuario(datos)


def test_no_se_puede_desactivar_al_unico_administrador(db, admin):
    with pytest.raises(ReglaNegocioError):
        ServicioAuth(db).actualizar_usuario(admin.id, UsuarioActualizar(activo=False))

    db.refresh(admin)
    assert admin.activo


def test_se_puede_desactivar_un_admin_si_hay_otro(db, admin):
    servicio = ServicioAuth(db)
    servicio.crear_usuario(
        UsuarioCrear(
            username="admin2",
            email="admin2@tienda.pe",
            nombre_completo="Segundo Administrador",
            password="Password123!",
            rol=RolUsuario.ADMIN,
        )
    )

    servicio.actualizar_usuario(admin.id, UsuarioActualizar(activo=False))

    db.refresh(admin)
    assert not admin.activo


def test_sesion_de_usuario_inactivo_no_se_restaura(db, vendedor):
    servicio = ServicioAuth(db)
    assert servicio.obtener_usuario_sesion(vendedor.id) is not None

    vendedor.activo = False
    db.commit()

    assert servicio.obtener_usuario_sesion(vendedor.id) is None
    assert servicio.obtener_usuario_sesion(None) is None
