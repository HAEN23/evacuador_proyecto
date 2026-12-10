"""La razón de la diferencia de aptitud nombra el objetivo que más pesa."""
import unittest
from dataclasses import replace

from evacuador.explicacion_ag import razon_diferencia
from evacuador.genetico import Configuracion


def _conf(o1=1.0, o2=0.5, o3=0.5, o4=0.3, **extra) -> Configuracion:
    aptitud = o1 / (1 + o2) / (1 + o3) / (1 + o4)
    base = dict(salidas=((0, 0), (5, 5)), o1=o1, o2=o2, o3=o3, o4=o4, aptitud=aptitud,
                riesgo_promedio=50.0, riesgo_max=80.0, personas_por_salida=(10, 10),
                t50=3, t90=8, t100=10, aglomeracion_max=6)
    base.update(extra)
    return Configuracion(**base)


class TestRazonDiferencia(unittest.TestCase):
    def test_nombra_la_aglomeracion(self):
        sup, inf = _conf(o4=0.2, aglomeracion_max=6), _conf(o4=0.8, aglomeracion_max=20)
        texto = razon_diferencia(sup, inf, "el mapa #1", "este mapa")
        self.assertIn("aglomeración", texto)
        self.assertIn("hasta 6 personas", texto)
        self.assertIn("20 en este mapa", texto)

    def test_nombra_el_riesgo(self):
        sup, inf = _conf(o2=0.3, riesgo_promedio=30.0), _conf(o2=1.2, riesgo_promedio=90.0)
        texto = razon_diferencia(sup, inf)
        self.assertIn("el riesgo", texto)
        self.assertIn("30", texto)
        self.assertIn("90", texto)

    def test_nombra_el_tiempo_y_las_personas_que_salen(self):
        self.assertIn("tiempo", razon_diferencia(_conf(o3=0.3, t90=5), _conf(o3=1.5, t90=14)))
        self.assertIn("personas que salen", razon_diferencia(_conf(o1=1.0), _conf(o1=0.5)))

    def test_menciona_un_segundo_objetivo_si_pesa_casi_igual(self):
        sup = _conf(o2=0.3, o4=0.2)
        inf = _conf(o2=1.0, o4=0.9)
        self.assertIn("También influye", razon_diferencia(sup, inf))

    def test_sin_diferencia_apreciable_lo_dice(self):
        self.assertIn("mínima", razon_diferencia(_conf(), _conf()))

    def test_aptitud_cero_no_falla(self):
        self.assertIn("aptitud 0", razon_diferencia(_conf(), replace(_conf(), aptitud=0.0)))


if __name__ == "__main__":
    unittest.main()
