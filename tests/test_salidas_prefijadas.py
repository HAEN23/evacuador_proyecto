"""El AG puede limitarse a las salidas prefijadas del escenario (CSV, editor o azar)."""
import unittest

from evacuador.genetico import ParametrosAG, optimizar
from evacuador.io_csv import cargar_csv
from evacuador.io_grupos import cargar_grupos
from evacuador.modelos import Escenario

RUTA = "data/"


class TestSalidasPrefijadas(unittest.TestCase):
    def _escenario(self, metas):
        esc = cargar_csv(RUTA + "b_humo_moderado.csv")
        return Escenario.desde_listas(esc.grid, esc.inicio, metas), cargar_grupos(RUTA + "grupos_b.csv")

    def test_las_salidas_elegidas_son_de_las_prefijadas(self):
        metas = [(0, 0), (0, 10), (6, 19), (11, 0), (11, 9), (4, 5)]
        esc, grupos = self._escenario(metas)
        metas = [m for m in metas if esc.grid[m[0]][m[1]] == 1]
        res = optimizar(esc, grupos, ParametrosAG(k=3, generaciones=15, semilla=1,
                                                  solo_salidas_del_escenario=True))
        for conf in res.top3:
            self.assertTrue(set(conf.salidas) <= set(metas), conf.salidas)

    def test_sin_la_opcion_puede_usar_cualquier_celda_libre(self):
        esc, grupos = self._escenario([(0, 0), (11, 19)])
        res = optimizar(esc, grupos, ParametrosAG(k=2, generaciones=10, semilla=1))
        self.assertEqual(len(res.mejor.salidas), 2)

    def test_faltan_salidas_para_k(self):
        esc, grupos = self._escenario([(0, 0), (11, 19)])
        with self.assertRaises(ValueError):
            optimizar(esc, grupos, ParametrosAG(k=3, generaciones=5, semilla=1,
                                                solo_salidas_del_escenario=True))

    def test_determinista(self):
        esc, grupos = self._escenario([(0, 0), (0, 10), (6, 19), (11, 9)])
        p = ParametrosAG(k=2, generaciones=10, semilla=3, solo_salidas_del_escenario=True)
        self.assertEqual(optimizar(esc, grupos, p).mejor, optimizar(esc, grupos, p).mejor)

    def test_k_de_2_a_10(self):
        for k in (0, 1, 11):
            with self.assertRaises(ValueError):
                ParametrosAG(k=k)
        for k in range(2, 11):
            ParametrosAG(k=k)

    def test_con_mas_salidas_que_k_el_ag_elige_k(self):
        metas = [(0, 0), (0, 10), (0, 19), (6, 0), (6, 10), (6, 19), (11, 0), (11, 10)]
        esc, grupos = self._escenario(metas)
        libres = [m for m in metas if esc.grid[m[0]][m[1]] == 1]
        res = optimizar(esc, grupos, ParametrosAG(k=4, generaciones=5, semilla=1,
                                                  solo_salidas_del_escenario=True))
        self.assertEqual(len(res.mejor.salidas), 4)
        self.assertTrue(set(res.mejor.salidas) <= set(libres))

    def test_salidas_utilizables_respeta_r1_y_r2(self):
        from evacuador.edicion_ag import salidas_utilizables
        esc, _ = self._escenario([(0, 0)])
        grid = [list(f) for f in esc.grid]
        grid[2][2], grid[2][3], grid[8][8], grid[5][5] = 1, 1, 1, 50
        u = salidas_utilizables(grid, [(2, 2), (2, 3), (8, 8), (5, 5)], 3)
        self.assertEqual(u, [(2, 2), (8, 8)])   # (2,3) muy cerca; (5,5) tiene humo

    def test_salidas_al_azar_no_caen_sobre_grupos(self):
        from evacuador.edicion_ag import DisenoAG
        esc, grupos = self._escenario([(0, 0)])
        d = DisenoAG()
        d.cargar(esc)
        d.poner_grupos(grupos)
        for semilla in range(60):
            d.generar_salidas(3, 3, semilla)
            self.assertFalse(set(d.salidas) & set(d.grupos), (semilla, d.salidas))

    def test_salida_manual_reemplaza_al_grupo_de_esa_celda(self):
        from evacuador.edicion_ag import DisenoAG
        esc, grupos = self._escenario([(0, 0)])
        d = DisenoAG()
        d.cargar(esc)
        d.poner_grupos(grupos)
        celda = next(iter(d.grupos))
        d.aplicar("salida", celda)
        self.assertIn(celda, d.salidas)
        self.assertNotIn(celda, d.grupos)


if __name__ == "__main__":
    unittest.main()


class TestKMenorQueLasColocadas(unittest.TestCase):
    """Con más salidas colocadas que k, el AG elige las mejores y entrega varios mapas."""

    def test_elige_k_de_las_colocadas_y_hay_varias_configuraciones(self):
        from evacuador.edicion_ag import salidas_utilizables
        esc = cargar_csv(RUTA + "b_humo_moderado.csv")
        grupos = cargar_grupos(RUTA + "grupos_b.csv")
        candidatas = [(0, 1), (1, 2), (6, 19), (11, 9), (5, 19), (9, 7), (11, 0)]
        esc = Escenario.desde_listas(esc.grid, esc.inicio, candidatas)
        usables = salidas_utilizables(esc.grid, esc.metas, 3)
        self.assertGreater(len(usables), 3)   # más candidatas válidas que k
        res = optimizar(esc, grupos, ParametrosAG(k=3, generaciones=15, semilla=1,
                                                  solo_salidas_del_escenario=True))
        self.assertGreater(len(res.top3), 1)
        for conf in res.top3:
            self.assertEqual(len(conf.salidas), 3)
            self.assertTrue(set(conf.salidas) <= set(candidatas), conf.salidas)

    def test_motivos_de_las_salidas_no_tomadas(self):
        from evacuador.edicion_ag import salidas_no_tomadas
        grid = [[1, 1, 1, 1, 1, 1, 1, 1],
                [0, 0, 0, 0, 0, 0, 0, 0],
                [1, 5, 1, 1, 1, 1, 1, 1]]
        colocadas = [(0, 0), (0, 1), (0, 5), (1, 3), (2, 1), (2, 7)]
        no = dict(salidas_no_tomadas(grid, colocadas, elegidas=[(0, 0), (2, 7)], d_min=3))
        self.assertNotIn((0, 0), no)               # elegida
        self.assertNotIn((2, 7), no)               # elegida
        self.assertIn("a menos de 3", no[(0, 1)])  # pegada a la elegida (0, 0)
        self.assertIn("prefirió otras", no[(0, 5)])  # válida, pero no elegida
        self.assertIn("muro", no[(1, 3)])
        self.assertIn("humo", no[(2, 1)])

