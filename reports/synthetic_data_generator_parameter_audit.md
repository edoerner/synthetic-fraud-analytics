# Auditoría de parámetros del generador sintético — gen-fraud-graph

**Fecha:** 2026-12-14
**Alcance:** inspección del código fuente de `~/Workspace/reference-gen-fraud-graph`
(commit `8665b9e`, versión `0.1.0`) y de los datasets `generated_v1` /
`generated_v2` en `~/Workspace/synthetic-fraud-analytics`.
**Restricción respetada:** no se modificó ningún archivo del generador, ni
datasets, ni se ejecutaron generaciones. Fase exclusivamente de análisis.

---

## 1. Resumen ejecutivo

El generador expone **pocos parámetros realmente útiles para reducir las
señales artificiales** observadas en `generated_v2`. El único mecanismo de
"dificultad" es el preset `hardness`, que controla únicamente tres valores:
`amount_jitter`, `ring_overlap` y `decoy_ratio` (`config.py:15-25`).

Las tres filtraciones observadas en `generated_v2` están **hardcodeadas en el
código** y no tienen parámetro de configuración:

| Filtración | Causa en código | ¿Configurable? |
|---|---|---|
| Montos: normal U(10,500) vs fraude ~9999 | `generator.py:198`, `typologies.py:81` | **Parcial** — solo el jitter del fraude; sin solape realista |
| Timestamps: 10:00 / 12:00 / 13:00 por clase | `generator.py:199`, `typologies.py:180,272` | **No** |
| Descripciones: 3 catálogos disjuntos por clase | `generator.py:25-36`, `typologies.py:20-44` | **No** (salvo monkey-patch en runtime, zona gris) |

Además, la estructura de red legítima es un grafo aleatorio uniforme sin
heterogeneidad de actividad (`generator.py:186-189`), y las cuentas decoy usan
IDs consecutivos (`typologies.py:256-260`), lo que las hace trivialmente
detectables por estructura.

**Conclusión principal:** con `hardness=high` se mejora la separación por
monto (rango fraude [4999.5, 14998.5] en vez de centinela exacto) y se duplican
los decoys y el solape de anillos, pero **las filtraciones temporales y de
descripción son estructurales e imposibles de eliminar por configuración**.
Cualquier mejora sustancial en esos ejes requiere post-procesamiento de los
CSV o una modificación futura del generador.

---

## 2. Archivos inspeccionados

Repositorio: `~/Workspace/reference-gen-fraud-graph` @ `8665b9e`

| Archivo | Contenido relevante |
|---|---|
| `src/gen_fraud_graph/config.py` | Dataclass `Config`, presets `_HARDNESS_PRESETS` (líneas 15-25, 28-88) |
| `src/gen_fraud_graph/generator.py` | Pipeline 3 fases; montos, timestamps y descripciones de txs normales hardcodeados (líneas 25-36, 116-119, 184-204) |
| `src/gen_fraud_graph/typologies.py` | `FraudRingGenerator`: monto centinela, jitter, solape, decoys (líneas 20-44, 52-288) |
| `src/gen_fraud_graph/cli.py` | Flags CLI (líneas 25-105) |
| `src/gen_fraud_graph/embeddings.py` | Providers `fake`/`local`/`openai` (líneas 14-108) |
| `src/gen_fraud_graph/exporters.py` | Headers CSV/Neptune (líneas 16-45) |
| `src/gen_fraud_graph/evaluate.py` | Harness de evaluación P/R/F1 (no afecta generación) |
| `src/gen_fraud_graph/verify.py` | Verificador de patrones (solo lectura) |
| `README.md` | Documentación de parámetros y escala |
| `~/Workspace/synthetic-fraud-analytics/docs/01_data_generation.md`, `docs/data_generation.md`, `src/data_generation/generate_dataset.py` | Configuración real usada en `generated_v1`/`generated_v2` |

Verificación empírica sobre `data/raw/generated_v2` (pandas):

- Normal: 9.000 tx, amount ∈ [10.07, 499.95], timestamp único `2024-01-01T10:00:00`, 10 descripciones.
- Fraude: 58 tx, amount ∈ [7502.77, 12411.99], timestamp único `2024-01-01T12:00:00`, 8 descripciones.
- Decoy: 24 tx, amount ∈ [7573.87, 12497.50], timestamp único `2024-01-01T13:00:00`, 7 descripciones.
- **Intersección de descripciones entre clases: vacía** (los 3 catálogos son disjuntos).

---

## 3. Inventario de parámetros configurables

### 3.1 Parámetros del dataclass `Config` (`config.py:28-88`)

| Parámetro | Tipo | Default | Efecto real verificado |
|---|---|---|---|
| `scale_factor` | float | 1.0 | `num_accounts = 10M × sf`, `num_transactions = 90M × sf`, `num_fraud_rings = max(10, 1000 × sf)` (`config.py:76-79`) |
| `num_fraud_rings` | int \| None | None → auto | Sobrescribe el conteo auto de anillos (`config.py:78-79`, `generator.py:358-364`) |
| `fraud_ring_depth_range` | tuple[int,int] | (4,7) | Rango de profundidad de **anillos de fraude y de decoys** (`typologies.py:134-135, 254-255`) |
| `embedding_provider` | `fake`/`local`/`openai` | `fake` | Backend de embeddings; `fake` = ruido aleatorio puro (`embeddings.py:80`) |
| `embedding_dim` | int | 768 | Dimensión de embeddings |
| `workers` | int | 1 | Solo paralelismo y sharding de archivos; **no afecta distribuciones** |
| `batches_per_worker` | int | 1 | Idem; solo fragmentación de CSVs |
| `output_format` | `csv`/`neptune` | `csv` | Solo headers/esquema de salida (`exporters.py:16-45`) |
| `compress` | bool | False | ZIP de salidas |
| `output_dir` | str | `data` | Directorio destino |
| `hardness` | `low`/`medium`/`high` | `low` | Preset → `amount_jitter`, `ring_overlap`, `decoy_ratio` (`config.py:15-25, 85-88`) |

Campos derivados (`init=False`): `num_accounts`, `num_transactions`,
`amount_jitter`, `ring_overlap`, `decoy_ratio` (`config.py:69-73`).

### 3.2 Presets de `hardness` (`config.py:15-25`)

| Preset | `amount_jitter` | `ring_overlap` | `decoy_ratio` |
|---|---|---|---|
| `low` | 0.0 | 0.0 | 0.0 |
| `medium` | 0.25 | 0.25 | 0.5 |
| `high` | 0.5 | 0.5 | 1.0 |

`generated_v1` usó `low`; `generated_v2` usó `medium` (verificado en
`docs/01_data_generation.md` y consistencia con los datos: jitter 0.25 ⇒
fraude ∈ [7500, 12500] ✔, `decoy_ratio` 0.5 × 10 anillos ≈ 5 decoys ✔).

### 3.3 Vías de configuración disponibles

- **CLI oficial** (`cli.py`): `--scale`, `--provider`, `--output`,
  `--workers`, `--batches`, `--format`, `--fraud-rings`, `--compress`,
  `--skip-accounts`, `--hardness`. **No expone** `fraud_ring_depth_range`,
  `embedding_dim`, ni los tres sub-parámetros del preset.
- **Wrapper del proyecto** (`src/data_generation/generate_dataset.py`):
  mismos flags que el CLI (mapeo 1:1 en `build_config`, líneas 128-138).
- **API Python**: cualquier campo del dataclass `Config`, incluido
  `fraud_ring_depth_range` y `embedding_dim`.

### 3.4 Matiz importante: override de atributos derivados

`amount_jitter`, `ring_overlap` y `decoy_ratio` son `field(init=False)`:
no se pueden pasar al constructor, pero **son atributos públicos mutables**
del dataclass (no `frozen`). Es posible hacer:

```python
cfg = Config(scale_factor=0.001, hardness="high", ...)
cfg.amount_jitter = 0.95   # fuera de los presets
```

antes de `FraudGraphGenerator(cfg).run()`. Esto **no modifica archivos del
generador** — es manipulación del objeto de configuración en runtime. Se
clasifica como "zona gris": legítimo como input, pero rompe la semántica del
preset `hardness`. Se documenta como opción, no como recomendación firmada.

---

## 4. Parámetros relacionados con montos

| Elemento | Valor | Ubicación | ¿Configurable? |
|---|---|---|---|
| Monto tx normal | `uniform(10, 500)` | `generator.py:198` | **No** — hardcodeado |
| Monto fraude base | `9999.00` | `typologies.py:81` (`amount` field) | **No** — es campo del dataclass `FraudRingGenerator`, pero `generator.py:358-364` no lo pasa ⇒ siempre default 9999 |
| Jitter fraude/decoy | `amount × (1 ± jitter)` | `typologies.py:88-94` | Solo vía `hardness` (0 / 0.25 / 0.5) o override de atributo |
| Monto decoy | **el mismo `_jittered_amount()` que el fraude** | `typologies.py:272` | Hereda el jitter; decoys siempre altos por diseño |
| Balance de cuenta | `uniform(100, 100000)` | `generator.py:116` | No |
| Risk score | `uniform(0, 1)` | `generator.py:117` | No |

**Análisis de solape:** el fraude con jitter `j` cubre
`[9999·(1−j), 9999·(1+j)]`. Para que el límite inferior toque el máximo
normal (500) se necesita `j ≥ 0.95`. El preset máximo (`high`, j=0.5) da
[4999.5, 14998.5] — **sigue siendo disjunto del rango normal**. Incluso con
override `j=1.0` el rango es [0, 19998] uniforme: solo ~2.5% de txs
fraudulentas caerían en [10,500].

**Conclusión A:** no es posible conseguir distribuciones de montos
parcialmente superpuestas de forma convincente mediante configuración. El
monto siempre separa clases (normal ≤500 vs fraude/decoy ≥~5000 con
`high`). El AUC ~0.464 reportado debería mejorar con `hardness=high` (rango
más ancho, más decoys altos), pero **nunca se eliminará la separación**.

---

## 5. Parámetros relacionados con tiempo

| Elemento | Valor | Ubicación | ¿Configurable? |
|---|---|---|---|
| Timestamp tx normal | `"2024-01-01T10:00:00"` (constante) | `generator.py:199` | **No** |
| Timestamp fraude | `"2024-01-01T12:00:00"` (constante) | `typologies.py:180` | **No** |
| Timestamp decoy | `"2024-01-01T13:00:00"` (constante) | `typologies.py:272` | **No** |
| `creation_date` cuenta | `"2023-01-01"` | `generator.py:118` | No |
| Fechas de inicio/fin, ventanas, separación temporal | — | no existen en el código | **No implementado** |

No hay ningún parámetro, preset ni input que introduzca variabilidad
temporal. La columna `timestamp` es un string con un único valor por clase.
**Esta filtración es estructural y no resoluble por configuración.** La única
vía sin tocar el generador sería post-procesar los CSV (muestreo de
timestamps), lo cual excede el alcance de "solo inputs".

---

## 6. Parámetros relacionados con descripciones

| Elemento | Ubicación | ¿Configurable? |
|---|---|---|
| `NORMAL_DESCRIPTIONS` (10 ítems) | `generator.py:25-36` | No — constante de módulo |
| `SUSPICIOUS_DESCRIPTIONS` (8 ítems) | `typologies.py:20-29` | No |
| `DECOY_DESCRIPTIONS` (8 ítems) | `typologies.py:35-44` | No |

Los tres catálogos son **mutuamente disjuntos** (verificado empíricamente:
intersección vacía en `generated_v2`). Cada clase usa exclusivamente su
lista ⇒ la descripción es una etiqueta perfecta.

**Zona gris (no recomendada sin decisión explícita):** las listas son
atributos de módulo leídos en tiempo de llamada
(`generator.py:191`, `typologies.py:174,267`). Monkey-patchear
`gen_fraud_graph.generator.NORMAL_DESCRIPTIONS` en el script de generación
alteraría las descripciones **sin editar archivos del generador**. Esto ya
roza "modificar el comportamiento del generador" y debería tratarse como
cambio de código, no como configuración.

**Efecto indirecto configurable:** `embedding_provider`. Con `fake`, la
columna `embedding` es ruido puro (no filtra, pero tampoco aporta). Con
`local`/`openai`, el embedding codifica la descripción ⇒ sigue filtrando la
clase (catálogos disjuntos), pero de forma semántica. Recomendación:
mantener `fake` para no añadir una columna de 768 dims inútil/engañosa.

---

## 7. Parámetros relacionados con cuentas, actividad y red

| Elemento | Implementación | ¿Configurable? |
|---|---|---|
| Nº de cuentas | `10M × scale_factor` (`config.py:76`) | Sí (`--scale`) |
| Nº de txs normales | `90M × scale_factor` (`config.py:77`) | Sí (`--scale`) — **siempre 9 tx/cuenta en promedio, uniforme** |
| Nº de anillos | `max(10, 1000×sf)` o `num_fraud_rings` explícito | Sí (`--fraud-rings` / API) |
| Profundidad de anillos | `fraud_ring_depth_range` | Sí vía API (no en CLI) |
| Solape entre anillos | `ring_overlap` ∈ {0, 0.25, 0.5} | Solo vía `hardness` |
| Nº de decoys | `round(num_rings × decoy_ratio)` | Solo vía `hardness` ({0, 0.5, 1.0}) |
| Cuentas de anillos | `random.sample` uniforme sobre todo el espacio (`typologies.py:143`) | No — ignora actividad previa |
| Cuentas decoy | **IDs consecutivos** `acc_{start+d}` (`typologies.py:256-260`) | No — trivialmente detectable |
| Topología txs normales | src/dst uniformes e independientes (`generator.py:186-189`) | No — grafo aleatorio Erdős-like, grados ~Poisson |
| Actividad por cuenta | Ningún modelo: cada cuenta tiene igual probabilidad en cada tx | No |
| Heterogeneidad de montos por cuenta | No existe | No |

**Observaciones clave:**

1. Las txs normales son pares uniformemente aleatorios ⇒ la red legítima es
   homogénea; no hay hubs, comunidades ni patrones de actividad.
2. Los anillos de fraude se construyen sobre cuentas **aleatorias**, no sobre
   cuentas con actividad previa ⇒ el fraude "cae del cielo" sobre cuentas que
   en el grafo normal tienen ~9 txs aleatorias.
3. Las cuentas decoy son **consecutivas** (`acc_260→261→262→...`), lo que
   permite detectarlas por rango de IDs sin análisis de red.
4. `fraud_ring_depth_range` controla también la profundidad de los decoys
   (mismo rango, `typologies.py:254-255`) — no se pueden variar por separado.
5. `workers`/`batches_per_worker` solo fragmentan archivos; no cambian
   distribuciones (salvo el seed por batch, irrelevante para la auditoría).
6. No hay parámetro de seed: anillos, decoys y embeddings `fake` son
   no deterministas entre corridas (`embeddings.py:80` usa `np.random.rand`
   sin seed; `typologies.py` usa `random` sin seed global).

---

## 8. Limitaciones NO resolubles mediante configuración

1. **Timestamps por clase** — 3 valores fijos; asociación determinística.
2. **Catálogos de descripciones disjuntos** — descripción = etiqueta.
3. **Rango de montos normales** U(10,500) fijo; **centinela de fraude**
   9999 con jitter acotado a ±50% (preset) — sin solape creíble.
4. **Decoys siempre de alto valor** (mismo monto que fraude) y **con
   cuentas consecutivas** — detectables por ID y por monto.
5. **Grafo normal homogéneo** — sin heterogeneidad de grado, actividad ni
   estructura comunitaria.
6. **Fraude sobre cuentas aleatorias** — sin relación con actividad.
7. **Sin variabilidad temporal real** — una sola fecha para todo el dataset.
8. **Embeddings `fake` = ruido**; `local`/`openai` codifican texto que ya
   filtra la clase.
9. **Sin seed global** — irreproducibilidad parcial (fraude/decoys/embeddings).

---

## 9. Tres escenarios de configuración propuestos

### Escenario A — Ajuste conservador (mínimo cambio vs `generated_v2`)

| Parámetro | Actual (v2) | Propuesto | Justificación |
|---|---|---|---|
| `hardness` | `medium` | `high` | jitter 0.25→0.5 (fraude ∈ [4999.5,14998.5]), overlap 0.25→0.5, decoys 0.5→1.0×anillos |
| `scale_factor` | 0.0001 | 0.0001 | Sin cambios |
| Resto | — | igual | — |

- **Efecto esperado:** montos fraude más dispersos; ~10 decoys en vez de ~5;
  más anillos compartiendo cuentas. Mejora marginal.
- **Riesgos:** timestamps y descripciones siguen filtrando perfectamente;
  el monto sigue separando clases (fraude ≥ ~5000 vs normal ≤ 500).
- **No resuelve:** nada de lo estructural del §8.

### Escenario B — Mayor heterogeneidad

| Parámetro | Actual | Propuesto | Justificación |
|---|---|---|---|
| `scale_factor` | 0.0001 | 0.001 (10k cuentas, 90k tx) | Mayor volumen diluye la prevalencia de fraude (~10× menos denso) y da más masa para análisis |
| `num_fraud_rings` | auto=10 | 30–50 explícito | Más patrones, más oportunidades de solape con `ring_overlap=0.5` |
| `fraud_ring_depth_range` | (4,7) | (3,10) | Mayor varianza de tamaños de patrón (vía API; no en CLI) |
| `hardness` | `medium` | `high` | Ver A |
| `embedding_provider` | `fake` | `fake` | Mantener |

- **Efecto esperado:** dataset ~10× mayor, ~55–85 cuentas en fraude sobre 10k,
  anillos de profundidad más variable, más decoys.
- **Riesgos:** el grafo normal sigue siendo uniforme; timestamps y
  descripciones intactos; decoys siguen siendo obvios por IDs consecutivos.
- **No resuelve:** topología, temporalidad, descripciones, solape de montos.

### Escenario C — Máxima dificultad alcanzable por configuración

| Parámetro | Actual | Propuesto | Justificación |
|---|---|---|---|
| `scale_factor` | 0.0001 | 0.001–0.01 | Escala media: suficiente volumen sin saturar |
| `num_fraud_rings` | auto | 50–200 explícito | Alta densidad de patrones con solape |
| `fraud_ring_depth_range` | (4,7) | (3,12) | Patrones muy heterogéneos |
| `hardness` | `medium` | `high` | Todos los sub-knobs al máximo |
| `amount_jitter` (override atributo) | 0.5 | **0.95–1.0** ⚠️ | Único modo de acercar montos fraude al rango normal; requiere mutar `cfg.amount_jitter` post-construcción (zona gris, §3.4) |
| `embedding_provider` | `fake` | `fake` | `local` añadiría embeddings semánticos que también filtran la clase |

- **Efecto esperado:** la señal de monto se degrada (fraude uniforme en
  [~500, ~20000] con j=0.95); la detección dependerá cada vez más de la
  topología de ciclos y del solape de anillos.
- **Riesgos:** con j≈1.0 los montos fraude dejan de ser informativos por
  completo (uniforme amplio), lo que puede ser *demasiado* ruido; override de
  atributo no está soportado por CLI ni documentado; **las filtraciones de
  timestamp y descripción permanecen intactas y seguirán permitiendo
  clasificación perfecta por esas vías**.
- **No resuelve:** §8 completo — para eliminar esas filtraciones se requiere
  post-procesamiento de CSVs o modificar el generador (etapa posterior).

---

## 10. Diseño de experimentos recomendado

Generar cada configuración en `data/raw/<exp_name>/` con el wrapper
`src/data_generation/generate_dataset.py` (añadiendo flags o un pequeño
script Python para `fraud_ring_depth_range` / overrides). **No sobrescribir
`generated_v1` ni `generated_v2`.**

### Experimentos (un factor a la vez donde sea posible)

| # | Experimento | Cambio vs v2 | Aísla |
|---|---|---|---|
| E0 | Reproducir v2 | `hardness=medium, scale=0.0001` | Baseline (varianza por falta de seed) |
| E1 | Solo hardness | `hardness=high` | Efecto de jitter/overlap/decoys |
| E2 | Solo escala | `scale=0.001`, resto igual | Efecto de dilución de fraude |
| E3 | Solo anillos | `num_fraud_rings=30` | Densidad de patrones |
| E4 | Solo profundidad | `depth_range=(3,12)` | Heterogeneidad estructural |
| E5 | Override monto | `amount_jitter=0.95` | Viabilidad del solape de montos |
| E6 | Combinación C | E1+E2+E3+E4 (+E5 si se acepta zona gris) | Escenario C |

### Métricas comparativas (sin umbrales arbitrarios)

**Montos** — por clase: mediana, p5/p95, rango; % de txs fraude dentro del
rango normal [10,500]; **AUC univariado de `amount`** (fraude vs resto,
fraude vs decoy por separado). Interpretación: AUC→0.5 = monto no
informativo; comparar E1 vs E5 para cuantificar el techo del jitter.

**Tiempo** — nº de timestamps únicos; tabla cruzada clase×hora; AUC de un
clasificador que use solo `timestamp`. Esperado: **idéntico en todos los
experimentos** (constantes en código) — sirve para documentar la
irreductibilidad.

**Descripciones** — frecuencia por clase; nº de descripciones exclusivas;
AUC/accuracy de un clasificador solo con `description`. Esperado:
**separación perfecta en todos** — evidencia de limitación estructural.

**Cuentas y actividad** — txs por cuenta (media, varianza, max); entropía de
la distribución de grados; concentración de contrapartes (top-k share);
montos por cuenta. Comparar E2/E3: ¿más escala cambia la homogeneidad?
(Esperado: no — el modelo de txs es uniforme.)

**Red y fraude** — nº y tamaño de patrones (`fraud_cases.csv`); distribución
de grados; nº de cuentas compartidas entre anillos (grafo de intersección de
`involved_accounts`); presencia de decoys (archivo `transactions_decoy.csv`);
proporción normal/fraude/decoy. Métrica clave para E4/E6: ¿el solape de
anillos (`ring_overlap=0.5`) genera componentes conexas que oculten anillos
individuales?

**Regla de interpretación:** comparar cada métrica entre E0–E6 en términos
relativos (ΔAUC, Δtimestamps únicos, Δcuentas compartidas). Los experimentos
E2–E5 que no muevan timestamps ni descripciones **confirman** que esas
filtraciones son invariantes a la configuración.

---

## 11. Recomendación para `generated_v3`

**Configuración recomendada (Escenario C moderado):**

```python
Config(
    scale_factor=0.001,          # 10k cuentas, 90k txs normales
    num_fraud_rings=75,          # ~8× más patrones que v2
    fraud_ring_depth_range=(3, 12),
    hardness="high",             # jitter 0.5, overlap 0.5, decoy_ratio 1.0
    embedding_provider="fake",
    workers=4,
    output_dir="data/raw/generated_v3",
)
```

- ~75 anillos × ~7.5 profundidad ≈ 560 txs fraude + ~75 decoys sobre 90k
  normales ⇒ prevalencia ~0.7%, mucho más realista que v2 (~0.6% pero con
  señales triviales).
- E5 (`amount_jitter=0.95` por override) como **experimento opcional** si se
  acepta la zona gris; sin él, el monto sigue siendo una señal fuerte.

**Expectativa honesta:** `generated_v3` mejorará la dificultad en monto
(parcial), topología (más anillos, solapes, decoys) y densidad de fraude.
**No mejorará** timestamps ni descripciones: seguirán permitiendo clasificar
con accuracy perfecta usando solo esas dos columnas. Si el objetivo del
proyecto es evaluar modelos que no dependan de señales triviales, será
necesario (a) post-procesar timestamps/descripciones en la capa
`data/processed`, o (b) evaluar una modificación del generador en una etapa
posterior, como ya anticipa el encargo.

---

## 12. Referencias de código

- `config.py:15-25` — presets hardness; `config.py:75-88` — derivados.
- `generator.py:198-199` — monto y timestamp de txs normales hardcodeados.
- `generator.py:186-191` — endpoints y descripción uniformes aleatorios.
- `generator.py:116-118` — balance/risk/date de cuentas.
- `typologies.py:81-94` — centinela 9999 y jitter.
- `typologies.py:134-165` — pool de cuentas y solape de anillos.
- `typologies.py:171-181` — timestamp `12:00` del fraude.
- `typologies.py:253-272` — decoys: cuentas consecutivas, timestamp `13:00`.
- `embeddings.py:79-80` — provider `fake` = `np.random.rand` sin seed.
- `cli.py:25-105` — flags expuestos (no incluyen `depth_range`, `dim`, ni
  sub-parámetros del preset).
- `synthetic-fraud-analytics/src/data_generation/generate_dataset.py:128-138`
  — wrapper usado para v1/v2.
