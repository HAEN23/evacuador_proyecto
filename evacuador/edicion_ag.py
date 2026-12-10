"""Lógica del editor del AG: el escenario, los grupos de personas y las salidas.

``DisenoAG`` extiende ``DisenoEscenario`` con un catálogo de grupos
(celda -> tamaño) y permite varias salidas, que se pueden colocar a mano o
generar al azar. Sin salidas colocadas el AG decide las suyas; con salidas colocadas
elige las k mejores entre ellas. Se guardan en la cabecera ``goal=`` del CSV.

Como en el AG, una salida solo puede ir en una celda libre (valor 1).

No importa ``tkinter``: el editor gráfico solo lo dibuja y le pasa los clics,
y las pruebas lo ejercitan directamente. El CSV necesita inicio y salida en
su cabecera; si el diseño no los tiene se usan la primera y la última celda
transitable.
"""
from __future__ import annotations

import random

from .config import BLOQUEADA, COSTO_MIN, NIVEL_HUMO_DEFECTO
from .edicion import DisenoEscenario, DisenoInvalido, Herramienta
from .genetico import K_PERMITIDOS, Grupo, decodificar, reparar
from .modelos import Escenario, Posicion

def salidas_utilizables(grid, salidas, d_min: int) -> list[Posicion]:
    """Salidas colocadas que cumplen R1 (celda libre) y R2 (a d_min o más entre sí).

    Se recorren en orden fila-columna y se descarta la que quede demasiado cerca de
    otra ya aceptada. El editor las usa para saber cuántas salidas válidas hay y avisar
    si el k pedido es mayor.
    """
    aceptadas: list[Posicion] = []
    for pos in sorted(set(salidas)):
        if grid[pos[0]][pos[1]] != COSTO_MIN:
            continue
        if all(abs(pos[0] - a[0]) + abs(pos[1] - a[1]) >= d_min for a in aceptadas):
            aceptadas.append(pos)
    return aceptadas


def salidas_no_tomadas(grid, colocadas, elegidas, d_min: int) -> list[tuple[Posicion, str]]:
    """Salidas colocadas por el usuario que una configuración del AG no usa, con el motivo.

    ``elegidas`` son las salidas de esa configuración. Cada salida colocada que no está entre
    ellas se devuelve con su motivo: estaba en un muro o sobre humo (R1), quedó demasiado
    cerca de otra (R2) o es válida pero el algoritmo prefirió otras con mayor aptitud.
    """
    utilizables = set(salidas_utilizables(grid, colocadas, d_min))
    usadas = set(elegidas)
    resultado: list[tuple[Posicion, str]] = []
    for pos in sorted(set(colocadas)):
        if pos in usadas:
            continue
        valor = grid[pos[0]][pos[1]]
        if valor == BLOQUEADA:
            motivo = "estaba sobre un muro (solo se admiten celdas libres)"
        elif valor != COSTO_MIN:
            motivo = "estaba sobre humo (solo se admiten celdas libres)"
        elif any(abs(pos[0] - e[0]) + abs(pos[1] - e[1]) < d_min for e in usadas):
            cerca = next(e for e in sorted(usadas)
                         if abs(pos[0] - e[0]) + abs(pos[1] - e[1]) < d_min)
            motivo = f"quedó a menos de {d_min} casillas de la salida elegida {cerca}"
        elif pos not in utilizables:
            motivo = f"quedó a menos de {d_min} casillas de otra salida colocada"
        else:
            motivo = "el algoritmo prefirió otras salidas con mayor aptitud"
        resultado.append((pos, motivo))
    return resultado


TAMANO_GRUPO_DEFECTO = 4
TAMANO_GRUPO_MAX = 99


class DisenoAG(DisenoEscenario):
    """Escenario en edición más los grupos de personas que se van a evacuar."""

    grupos: dict[Posicion, int]   # celda -> personas; `nueva` lo inicia vacío

    # -- Cambios de estructura -------------------------------------------------

    def nueva(self, filas: int, columnas: int) -> None:
        super().nueva(filas, columnas)
        self.grupos = {}
        self.salidas = []

    def restaurar(self) -> None:
        """Devuelve todas las celdas a libres y quita grupos y salidas."""
        super().restaurar()
        self.grupos = {}
        self.salidas = []

    def cargar(self, esc: Escenario) -> None:
        """Carga un escenario y conserva los grupos que sigan siendo válidos.

        Las salidas del CSV que no estén en una celda libre se descartan.
        """
        super().cargar(esc)
        self.grupos = {p: t for p, t in self.grupos.items()
                       if self.dentro(p) and self.valor(p) != BLOQUEADA}
        self.salidas = [s for s in self.salidas if self.valor(s) == COSTO_MIN]

    # -- Pintura ---------------------------------------------------------------

    def aplicar(self, herramienta: Herramienta | str, pos: Posicion,
                nivel_humo: int = NIVEL_HUMO_DEFECTO,
                tamano: int = TAMANO_GRUPO_DEFECTO) -> None:
        """Como ``DisenoEscenario.aplicar`` más la herramienta GRUPO.

        GRUPO coloca (o cambia el tamaño de) un grupo; una pared o BORRAR lo quitan.
        SALIDA agrega una salida (deja la celda libre); pared, humo o BORRAR la quitan.
        """
        if not self.dentro(pos):
            return
        herramienta = Herramienta(herramienta)
        if herramienta is Herramienta.GRUPO:
            self.grupos[pos] = min(max(int(tamano), 1), TAMANO_GRUPO_MAX)
            self._despejar(pos)
            return
        super().aplicar(herramienta, pos, nivel_humo)
        if herramienta is Herramienta.BORRAR or self.valor(pos) == BLOQUEADA:
            self.grupos.pop(pos, None)
        if self.valor(pos) != COSTO_MIN and pos in self.salidas:
            self.salidas.remove(pos)   # el humo invalida una salida

    def _colocar_salida(self, pos: Posicion) -> None:
        """A diferencia del editor de la v1, aquí puede haber varias salidas."""
        self._poner(pos, COSTO_MIN)
        self.grupos.pop(pos, None)   # una celda no es a la vez grupo y salida
        if pos not in self.salidas:
            self.salidas.append(pos)

    def _quitar_marcas(self, pos: Posicion) -> None:
        if pos == self.inicio:
            self.inicio = None
        if pos in self.salidas:
            self.salidas.remove(pos)

    def generar_salidas(self, k: int, d_min: int, semilla: int | None = None) -> None:
        """Coloca k salidas al azar en celdas libres, a d_min o más entre sí.

        Usa la misma decodificación y reparación que el AG; evita las celdas con grupos.
        Lanza ValueError si no caben k salidas con esa distancia.
        """
        # Una salida nunca se sortea sobre la celda de un grupo de personas.
        validas = tuple((f, c) for f in range(self.filas) for c in range(self.columnas)
                        if self.grid[f][c] == COSTO_MIN and (f, c) not in self.grupos)
        rng = random.Random(semilla)
        genes = [rng.random() for _ in range(2 * k)]
        posiciones = reparar(decodificar(genes, self.filas, self.columnas),
                             validas, frozenset(validas), d_min)
        if posiciones is None:
            raise ValueError(f"No caben {k} salidas en celdas libres a una distancia "
                             f"mínima de {d_min}")
        self.salidas = sorted(posiciones)

    def generar_salidas_aleatorias(self, semilla: int | None = None) -> tuple[int, int]:
        """Sortea k (2, 3 o 4) y la distancia mínima, y coloca las salidas al azar.

        La distancia mínima va de 2 a un cuarto de (filas + columnas); si con ella
        no caben las k salidas, se baja hasta que quepan. Devuelve (k, d_min).
        """
        rng = random.Random(semilla)
        k = rng.choice(K_PERMITIDOS)
        d_min = rng.randint(2, max(2, (self.filas + self.columnas) // 4))
        for d in range(d_min, 0, -1):
            try:
                self.generar_salidas(k, d, rng.randrange(10**9))
                return k, d
            except ValueError:
                continue
        raise ValueError(f"No caben {k} salidas en las celdas libres del escenario")

    def poner_grupos(self, grupos: list[Grupo]) -> None:
        """Reemplaza los grupos. Lanza ValueError si alguno cae fuera del mapa o en un muro."""
        nuevos: dict[Posicion, int] = {}
        for g in grupos:
            if not self.dentro(g.celda):
                raise ValueError(f"El grupo en {g.celda} queda fuera de la cuadrícula "
                                 f"de {self.filas} × {self.columnas}")
            if self.valor(g.celda) == BLOQUEADA:
                raise ValueError(f"El grupo en {g.celda} está sobre una celda bloqueada")
            nuevos[g.celda] = nuevos.get(g.celda, 0) + g.tamano
        self.grupos = nuevos

    # -- Conversión ------------------------------------------------------------

    def lista_grupos(self) -> list[Grupo]:
        """Grupos en orden fila-columna."""
        return [Grupo(p, t) for p, t in sorted(self.grupos.items())]

    @property
    def personas(self) -> int:
        return sum(self.grupos.values())

    def a_escenario(self) -> Escenario:
        """Convierte la cuadrícula en ``Escenario``.

        Si faltan el inicio o la salida (que el AG no usa), se completan con la
        primera y la última celda transitable para que el CSV sea válido.

        Raises:
            DisenoInvalido: si todas las celdas están bloqueadas.
        """
        transitables = [(f, c) for f in range(self.filas) for c in range(self.columnas)
                        if self.grid[f][c] != BLOQUEADA]
        if not transitables:
            raise DisenoInvalido("Escenario inválido", "Todas las celdas están bloqueadas.")
        inicio = self.inicio
        if inicio is None or self.valor(inicio) == BLOQUEADA:
            inicio = transitables[0]
        salidas = [s for s in self.salidas if self.valor(s) != BLOQUEADA] or [transitables[-1]]
        try:
            return Escenario.desde_listas(self.grid, inicio, salidas)
        except ValueError as exc:
            raise DisenoInvalido("Escenario inválido", str(exc)) from exc
