# Sistema de Evacuación Táctica: UCS (proyecto 1) y EvacuAG (proyecto 2)

Planta industrial subterránea modelada como cuadrícula estática, con humo tóxico.

- **Proyecto 1, UCS:** planificación de la ruta de evacuación de menor riesgo acumulado
  con Búsqueda de Costo Uniforme.
- **Proyecto 2, EvacuAG:** un **algoritmo genético** que decide dónde ubicar las salidas
  de emergencia para que evacúen todos los grupos de personas con poco riesgo, poco tiempo
  y poca aglomeración. Usa el UCS del proyecto 1 como función de evaluación.

Incluye una línea de comandos y una interfaz gráfica de escritorio.

**Integrantes:** Heber Alexander Escobar Nuricumbo, Edy Jordan González Abarca  
**Materia:** Fundamentos De Inteligencia Artificial  
**Institución:** Universidad Politécnica de Chiapas

## Modelo

| Valor de celda | Significado |
|---|---|
| 0 | Bloqueada (fuego, pared, humo letal) |
| 1 | Libre y limpia |
| 2-99 | Libre con concentración creciente de tóxico |

Costo de moverse a una celda = valor de la celda destino (la celda de inicio no cuesta).
Movimientos N, S, E, O, sin diagonales. Hay una celda de inicio y una o más salidas.
Una celda cuenta "con humo" desde el valor 2 (`UMBRAL_HUMO = 2` en `config.py`).

### PEAS

| | |
|---|---|
| **Medida de desempeño** | Minimizar el riesgo acumulado (suma de costos de las celdas recorridas) y completar la evacuación |
| **Entorno** | Cuadrícula de una planta industrial con paredes, fuego y zonas con humo |
| **Actuadores** | Moverse al norte, sur, este u oeste |
| **Sensores** | Conoce el mapa completo y su posición |

**Tipo de entorno:** totalmente observable, determinista, estático (el humo no se
propaga), discreto, de un solo agente y conocido.

## Algoritmo: Búsqueda de Costo Uniforme (UCS)

- Búsqueda **no informada**: no usa heurística, solo el costo real acumulado g(n).
- Frontera: cola de prioridad (`heapq`) ordenada por g(n).
- La prueba de meta se hace **al expandir** el nodo, no al generarlo; por eso la ruta es óptima.
- Completo y óptimo con costos positivos (aquí todos son ≥ 1).
- Guarda el mejor g por celda, ignora entradas obsoletas de la cola y reconstruye la ruta con un diccionario de padres.
- Complejidad en cuadrícula: O(N log N), con N = filas × columnas.
- Métricas: costo, pasos, celdas con humo atravesadas, nodos expandidos, tiempo en ms y el orden de las celdas exploradas (el "rastro").
- Si no hay ruta, lo reporta sin fallar e indica cuántos nodos exploró.

UCS **no es un algoritmo genético**: es una búsqueda sistemática y no informada.
Los algoritmos genéticos son metaheurísticas de optimización, otra familia; por eso
EvacuAG se construyó aparte y solo **llama** a UCS para evaluar cada configuración.

## EvacuAG: algoritmo genético para ubicar salidas

**Problema.** Dada la planta con humo y varios **grupos de personas** (fila, columna,
tamaño), elegir las posiciones de **k salidas** (2 a 10) que mejoren la evacuación.

**Individuo.** Lista de `2k` números reales en [0, 1]: `[x1, y1, x2, y2, ...]`. Cada par
se decodifica a una celda (`fila = int(y*(F-1)+0.5)`, `col = int(x*(C-1)+0.5)`) y se
**repara** a la celda libre válida más cercana, con distancia Manhattan mínima `d_min`
entre salidas (por defecto 3).

**Aptitud** (en [0, 1], mayor es mejor):

```
Aptitud = O1 · 1/(1+O2) · 1/(1+O3) · 1/(1+O4)
```

| Objetivo | Significado | Se busca |
|---|---|---|
| O1 | Personas que salen / total | Maximizar |
| O2 | Riesgo por persona / referencia (R_ref) | Minimizar |
| O3 | Tiempo en que sale el 90 % (T90) / referencia (T_ref) | Minimizar |
| O4 | Personas en la peor ventana de 5 s de una salida / personas que salen | Minimizar |

Para evaluar una configuración se ejecuta **un UCS por grupo** con todas las salidas como
metas: cada grupo va a la salida de **menor riesgo acumulado** (no necesariamente la
misma para todos). 1 casilla = 1 s. Un grupo sin ruta no cuenta en O1.

**Operadores.** Población 20, 100 generaciones. Selección por torneo de 3, cruza
aritmética (p = 0.80, un solo α por hijo), mutación gaussiana (p individuo 0.30, p gen 0.25,
σ = 0.30), elitismo de 2 individuos. Una caché evita reevaluar configuraciones repetidas y
todo es reproducible con la semilla. El resultado incluye el **top 3** de configuraciones
distintas.

### Salidas que coloca el usuario

- **Interfaz gráfica:** el AG usa **todas las salidas colocadas en el mapa** (a mano,
  desde un CSV o generadas al azar) que estén en celdas libres (valor 1) y separadas por
  `d_min` o más. **k se ajusta solo** a ese número (máximo 10). Hacen falta al menos 2.
  Las salidas al azar no caen sobre grupos de personas.
- **Terminal:** `optimizar` busca las salidas en cualquier celda libre. Con
  `--solo-salidas-del-escenario` elige únicamente entre las salidas (`goal=`) del CSV.

### Archivos de ejemplo (`data/`)

| Caso | Escenario | Grupos | k | Aptitud (semilla 1) |
|---|---|---|---|---|
| 1. Humo moderado | `b_humo_moderado.csv` | `grupos_b.csv` | 3 | 0.2773 |
| 2. Mucho humo | `c_mucho_humo.csv` | `grupos_c.csv` | 2 | 0.2695 (igual al óptimo exhaustivo) |
| 3. Mapa grande | `d_mapa_grande.csv` | `grupos_d.csv` | 4 | 0.4210 |
| 4. Grupo atrapado | `f_grupo_atrapado.csv` | `grupos_f.csv` | 2 | 0.2685 (O1 = 90.3 %) |

Formato de grupos: `fila,columna,tamano` (una fila por grupo). Los resultados completos
del informe están en `docs/RESULTADOS_AG.md` y `docs/resultados_ag/`.

## Requisitos

- **Núcleo y línea de comandos:** solo la biblioteca estándar de Python 3.10 o superior.
- **Gráfico e interfaz gráfica:** `tkinter`, `matplotlib` y `numpy`.

```
sudo apt install python3-tk            # Debian, Ubuntu, Kali
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Uso

### Línea de comandos

```
python -m evacuador generar data/mi_escenario.csv --filas 15 --cols 25 --seed 7
python -m evacuador resolver data/mi_escenario.csv
python -m evacuador resolver data/mi_escenario.csv --animar --pausa 0.03
python -m evacuador resolver data/mi_escenario.csv --grafico
python -m evacuador experimentos --csv resultados.csv --guardar-escenarios data/
```

### Interfaz gráfica

```
python -m evacuador gui
```

Permite abrir un escenario CSV, diseñarlo con el editor interactivo (paredes,
humo, inicio, salida y zoom), calcular la ruta y ver el mapa de riesgo con las métricas.
Si no existe ruta, muestra el aviso de **situación crítica**.
También funciona `python -m evacuador.gui`.

Para EvacuAG, en el menú **Algoritmo genético**: abrir un escenario, colocar o generar
grupos y salidas, elegir los parámetros y pulsar **Ejecutar algoritmo genético (F5)**.
El resultado muestra el mapa del top 3, la evolución, la curva de evacuación, la
comparación con *sus salidas* y las tablas por generación.

### Algoritmo genético por terminal

```
python -m evacuador optimizar data/b_humo_moderado.csv --grupos data/grupos_b.csv --k 3 --semilla 1
python -m evacuador optimizar data/b_humo_moderado.csv --grupos data/grupos_b.csv --k 3 --semilla 1 --salida salida_ag --grafico
python -m evacuador experimentos-ag --help      # AG contra azar y búsqueda exhaustiva
python -m evacuador ajuste-ag --help            # barrido de sigma y elitismo
```

Parámetros de `optimizar`: `--k`, `--d-min`, `--poblacion`, `--generaciones`, `--p-evac`,
`--ventana`, `--semilla`, `--salida CARPETA` (guarda `historial.csv` y `top3.csv`) y
`--solo-salidas-del-escenario`. Con `--grafico` genera las figuras (requiere matplotlib).

### Formato CSV

```
# start=0,0 goal=11,19
1,1,0,1,...
```

Con varias salidas: `goal=11,19;0,19`.

### Pruebas

```
python -m unittest discover -s tests -v
```

Son **135 pruebas**: UCS (óptimo, sin ruta, varias salidas), modelos, generador y CSV,
experimentos, lógica del editor, el algoritmo genético (decodificación, reparación,
operadores, aptitud, reproducibilidad, salidas del escenario), dibujo de mapas y reglas de
arquitectura. Las pruebas del dibujo requieren `matplotlib` y `numpy`; sin ellos se
saltan. Instale antes `pip install -r requirements.txt` para que corran todas.

## Experimentos

Reproducibles con `python -m evacuador experimentos` (los escenarios usan semilla fija).
El tiempo depende de la máquina, por eso no se incluye.

| Escenario | Tamaño | Costo | Pasos | Con humo | Nodos expandidos |
|---|---|---|---|---|---|
| A. Sin humo | 12x20 | 30 | 30 | 0 | 206 |
| B. Humo moderado | 12x20 | 437 | 32 | 9 | 139 |
| C. Mucho humo | 15x25 | 376 | 40 | 11 | 266 |
| D. Mapa grande | 40x40 | 146 | 90 | 3 | 1022 |
| E. Sin ruta (aislado) | 4x4 | sin ruta | - | - | 8 |

- En **A** el costo es igual a los pasos, porque todas las celdas cuestan 1.
- En **B, C y D** el agente rodea el humo: la ruta es más larga en pasos pero de menor riesgo.
- En **E** el agente está aislado y UCS lo detecta tras explorar solo 8 celdas.

## Arquitectura

Arquitectura **modular por capas**, con una regla central: **las dependencias
apuntan siempre hacia el núcleo del dominio, nunca al revés.** Hay dos capas de
presentación (terminal e interfaz gráfica) que usan el mismo núcleo.

```
        ┌────────────────────┐          ┌───────────────────────────────┐
        │  cli.py            │          │  gui/  app · editor · result. │   Presentación
        │  (terminal)        │          │  tema · dialogos  (tkinter)   │
        └─────────┬──────────┘          └───────────────┬───────────────┘
                  │                                     │
                  └──────────────────┬──────────────────┘
                                     │ usan
        ┌────────────────────┬───────┴────────────┬─────────────────┐
        ▼                    ▼                    ▼                 ▼
 ┌─────────────┐     ┌──────────────┐     ┌─────────────────┐  ┌─────────┐
 │ io_csv.py   │     │ generador.py │     │visualizacion.py │  │ ucs.py  │  Servicios
 │ (archivos)  │     │ edicion.py   │     │ (ASCII, mapa)   │  │ (búsq.) │  y algoritmo
 └──────┬──────┘     └──────┬───────┘     └────────┬────────┘  └────┬────┘
        │                   └──────────────────────┼────────────────┘
        └──────────────────────────────────────────┤
                                                   ▼
                                         ┌───────────────────┐
                                         │   modelos.py      │  Escenario y Resultado
                                         │   (dominio)       │  (inmutables, validados)
                                         └─────────┬─────────┘
                                                   ▼
                                         ┌───────────────────┐
                                         │   config.py       │  Constantes del modelo
                                         └───────────────────┘
```

| Módulo | Responsabilidad | No debe hacer |
|---|---|---|
| `config.py` | Constantes (0 = bloqueada, 1-99, umbral de humo, movimientos) | Tener lógica |
| `modelos.py` | `Escenario` y `Resultado`; validan sus datos al crearse | Leer archivos ni imprimir |
| `ucs.py` | El algoritmo y sus métricas | Imprimir, leer CSV, dibujar |
| `generador.py` | Crear escenarios reproducibles con semilla | Resolver ni dibujar |
| `io_csv.py` | Guardar y cargar escenarios | Conocer el algoritmo |
| `edicion.py` | Lógica del editor: herramientas de pintura, inicio/salida únicos, validación | Importar `tkinter` |
| `visualizacion.py` | ASCII, animación y `dibujar_mapa` (el único lugar donde se dibuja el mapa) | Modificar datos ni calcular rutas |
| `experimentos.py` | Correr UCS en varios escenarios y armar la tabla | Imprimir ni escribir archivos |
| `genetico.py` | **EvacuAG**: decodificar, reparar, aptitud (`evaluar`), operadores y `optimizar` | Dibujar ni imprimir |
| `io_grupos.py` | Guardar y cargar el CSV de grupos de personas | Conocer el algoritmo |
| `edicion_ag.py` | Lógica del editor del AG: grupos, salidas, salidas utilizables | Importar `tkinter` |
| `explicacion_ag.py` | Texto que explica por qué una configuración tiene más aptitud que otra | Importar `tkinter` |
| `experimentos_ag.py` | AG contra azar y búsqueda exhaustiva, barrido de parámetros | Imprimir ni escribir archivos |
| `visualizacion_ag.py` | Figuras del AG; reciben figura y ejes (`matplotlib` solo dentro de las funciones) | Modificar datos |
| `cli.py` | Leer argumentos y conectar las piezas | Contener lógica de negocio |
| `gui/tema.py` | Paleta, tipografía y estilos de la interfaz | Importar otras vistas |
| `gui/dialogos.py` | Diálogo «Guardar como CSV» compartido por el editor y la vista de resultado | Importar otras vistas |
| `gui/app.py` | Ventana principal, menús y navegación entre vistas (única que conoce a las demás vistas) | Contener lógica de negocio |
| `gui/editor.py` | Dibuja el editor y le pasa los clics a `edicion.py` | Decidir qué hace cada herramienta |
| `gui/resultado.py` | Métricas y marco del mapa (el dibujo lo hace `visualizacion.py`) | Calcular rutas ni dibujar por su cuenta |
| `gui/editor_ag.py` | Editor del AG: grupos, salidas, parámetros y ejecución | Decidir reglas (las tiene `edicion_ag.py`) |
| `gui/resultado_ag.py` | Pestañas de resultados del AG (el dibujo lo hace `visualizacion_ag.py`) | Calcular ni dibujar por su cuenta |

### Principios de diseño

- **Una responsabilidad por módulo.** Si un archivo hace dos cosas, se divide.
- **Dominio puro.** `modelos.py` y `ucs.py` no hacen entrada/salida. Se prueban sin archivos ni pantalla.
- **Entrada/salida en los bordes.** Solo las capas de presentación, `io_csv.py` y `visualizacion.py` tocan el exterior.
- **Datos inmutables.** `Escenario` y `Resultado` no se modifican después de crearse.
- **Validar antes de calcular.** La transitabilidad (celda ≠ 0) se comprueba antes de usar el costo.
- **Constantes en un solo lugar.** Cambiar el modelo de costos implica editar solo `config.py`.
- **La interfaz no toca el algoritmo.** Terminal e interfaz gráfica usan el mismo `Escenario`, el mismo `buscar_ucs` y el mismo `Resultado`.

### Dónde va cada cosa nueva

| Quiero agregar... | Va en... |
|---|---|
| Un nuevo parámetro o constante del modelo | `config.py` |
| Un nuevo dato del escenario o del resultado | `modelos.py` |
| Una nueva métrica de la búsqueda | `ucs.py` (y el campo en `Resultado`) |
| Una nueva forma de generar mapas | `generador.py` |
| Otro formato de archivo | `io_csv.py` (o un módulo `io_*.py` nuevo) |
| Una nueva herramienta de pintura o regla del editor | `edicion.py` (y su botón en `gui/editor.py`) |
| Un nuevo tipo de gráfico o tabla | `visualizacion.py` |
| Un nuevo comando de terminal | `cli.py`, que solo llama a los módulos anteriores |
| Un color o estilo de la interfaz | `gui/tema.py` |
| Una nueva pantalla o control de la interfaz | `gui/app.py`, `gui/editor.py` o `gui/resultado.py` |

### Reglas para evitar código espagueti

1. Las importaciones solo van **hacia abajo** en el diagrama. `ucs.py` nunca importa `cli.py`, `gui/` ni `visualizacion.py`.
2. **Sin importaciones circulares** entre módulos del mismo nivel. Si dos módulos necesitan lo mismo (por ejemplo la paleta de colores: `gui/tema.py`), va en un tercer módulo del que ambos dependan.
3. Prohibido `print` e `input` fuera de `cli.py` y `visualizacion.py`.
4. Funciones cortas, con una sola tarea y con tipos (`type hints`).
5. Todo comportamiento nuevo trae su prueba en `tests/`.
6. Sin números mágicos: si un valor tiene significado, va a `config.py`.
7. Lo mismo no se dibuja ni se calcula en dos sitios: una función compartida.
8. Nada de estado global. Las vistas reciben lo que necesitan por argumentos.

Las reglas 1, 2 y 3 y el aislamiento de `tkinter` las verifica `tests/test_arquitectura.py`: si alguien las rompe, las pruebas fallan.

## Flujo de trabajo con Git

```
main      → código estable y verificado (lo que se entrega)
develop   → integración del trabajo de ambos
edy / feature/...  → trabajo individual
```

1. Nadie hace push directo a `main` ni a `develop`.
2. Cada tarea se trabaja en su propia rama, creada desde `develop`.
3. Antes de abrir un Pull Request, correr las pruebas (deben dar `OK`).
4. El Pull Request va hacia `develop` y lo revisa el otro integrante.
5. Cuando `develop` esté probado y completo, se hace el Pull Request final hacia `main`.

Mensajes de commit claros: `Agrega script de experimentos`, no `cambios`.

## Estado del proyecto y tareas

### Hecho
- [x] Modelo de celdas y propuesta (PEAS, entorno, transiciones)
- [x] Algoritmo UCS con métricas (costo, pasos, celdas de humo, nodos, tiempo)
- [x] Generador de escenarios con semilla
- [x] Guardar y cargar escenarios en CSV (editor, vista de resultado y menú Archivo › Guardar escenario como CSV…, Ctrl+S)
- [x] Visualización en terminal: ASCII, rastro de casillas exploradas y animación
- [x] Visualización gráfica (`--grafico`) con matplotlib
- [x] Pruebas unitarias del núcleo, los experimentos, la lógica del editor, el dibujo del mapa y la arquitectura (39)
- [x] Interfaz gráfica: inicio, editor de escenarios y vista de resultados
- [x] Estructura modular y README
- [x] Nombre unificado: **Sistema de Evacuación Táctica**
- [x] Interfaz gráfica fusionada en `develop` y verificada a mano en Linux (escenarios, editor, guardado, errores y menús)
- [x] Script de experimentos (`python -m evacuador experimentos`) y 5 escenarios en `data/`
- [x] Criterio de humo alineado: `UMBRAL_HUMO = 2` en `config.py`
- [x] Refactor de la interfaz: subpaquete `gui/`, `tema.py` (sin importaciones circulares), `edicion.py` (lógica del editor sin `tkinter`), `dibujar_mapa` compartido, sin estado global y comando `python -m evacuador gui`
- [x] Informe: PEAS, modelo, algoritmo, experimentos, análisis, limitaciones, conclusiones
- [x] Pull Request final de `develop` a `main`
- [x] **EvacuAG** (proyecto 2): algoritmo genético con aptitud multiobjetivo, top 3, caché y reproducibilidad por semilla
- [x] Comandos `optimizar`, `experimentos-ag` y `ajuste-ag`; editor y resultados del AG en la interfaz
- [x] Comparación con salidas al azar y búsqueda exhaustiva; ajuste de sigma (0.10 → 0.30) validado con semillas nuevas
- [x] Salidas colocadas por el usuario (CSV, editor o azar) y k de 2 a 10
- [x] 135 pruebas automáticas

### Limitaciones conocidas (para el informe)
- El ambiente es **estático**: el humo no se propaga durante la evacuación.
- El costo es **lineal** respecto a la concentración de tóxico; es una decisión de modelado.
- El generador coloca inicio y salida en esquinas opuestas.
- Las vistas de la interfaz gráfica se verificaron a mano; solo su lógica (`edicion.py`) tiene pruebas automáticas.
- Sin movimientos diagonales y un solo agente.
- **EvacuAG:** cada grupo se mueve como una sola entidad por la ruta de menor riesgo, sin
  simular el movimiento ni colas en las salidas; la aglomeración O4 se estima con una
  ventana de 5 s. Los grupos eligen salida por riesgo, no por capacidad, así que la carga
  solo se reparte moviendo las salidas.
- Es una metaheurística: no garantiza el óptimo (solo se comprobó contra la búsqueda exhaustiva con k = 2).
- Los experimentos del informe usan k = 2, 3 y 4, aunque el sistema acepta hasta 10.

### Trabajo futuro
- Humo dinámico con replanificación.
- A\* con heurística (distancia Manhattan ponderada).
- Comparación con BFS y Dijkstra.
- Varios agentes.
- Costos no lineales respecto a la concentración de tóxico.
- EvacuAG: simulación de colas en las salidas, humo que se propaga, optimización multiobjetivo (frente de Pareto) y criterio de paro por estancamiento.