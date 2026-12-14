# Plan experimental para `generated_v3`

**Fecha:** 2026-12-14  
**Estado:** plan preparado; no se ejecutaron generaciones ni se modificaron datasets.  
**Alcance:** `~/Workspace/synthetic-fraud-analytics` + generador de referencia `~/Workspace/reference-gen-fraud-graph`.

---

## 1. Resumen ejecutivo

`generated_v3` debe tratarse como una nueva versión experimental, no como una
regeneración trivial de `generated_v2`. La auditoría de parámetros muestra que
`gen-fraud-graph 0.1.0` solo permite modificar un conjunto limitado de
parámetros; las filtraciones principales por timestamp y descripción están
hardcodeadas y no pueden eliminarse por configuración.

Este plan define cuatro experimentos controlados **E1–E4**, cada uno aislando
un factor respecto al baseline `generated_v2`:

| Experimento | Factor aislado | Cambio principal |
|---|---|---|
| E1 | Dificultad/preset | `hardness: medium → high` |
| E2 | Escala | `scale_factor: 0.0001 → 0.001` |
| E3 | Densidad de patrones | `num_fraud_rings: auto(10) → 30` |
| E4 | Heterogeneidad estructural | `fraud_ring_depth_range: (4,7) → (3,12)` |

Se conserva la numeración E1–E4 propuesta por la auditoría para mantener
comparabilidad con su análisis de sensibilidad.

`generated_v2` existente se usa como baseline. No es necesario regenerarlo
salvo que se quiera una réplica fresca del baseline; en ese caso debería
guardarse como `data/raw/generated_v3_e0`, no como `generated_v2`.

La decisión final para `generated_v3` debe basarse en las métricas
comparativas de §8. Ningún experimento E1–E4 eliminará las filtraciones de
timestamp ni descripción; si el objetivo es un dataset sin esas señales, será
necesario un paso posterior de post-procesamiento o una modificación futura
del generador.

---

## 2. Estado verificado de los repositorios

### 2.1 Repositorio principal

- Ruta: `~/Workspace/synthetic-fraud-analytics`
- Rama: `main`
- HEAD observado: `ea531c8` (`feat: add week 4 diagnostic association analysis notebook`)
- Estado Git antes de crear este informe: limpio salvo
  `reports/synthetic_data_generator_parameter_audit.md` como archivo no
  versionado.
- Datasets presentes localmente, pero git-ignorados:
  - `data/raw/generated_v1/`
  - `data/raw/generated_v2/`
  - `data/processed/`

### 2.2 Repositorio generador

- Ruta: `~/Workspace/reference-gen-fraud-graph`
- Rama: `main`
- HEAD observado: `8665b9e`
- Tag exacto: `v0.1.0`
- Estado Git: limpio.
- Versión instalada en `.venv`: `gen-fraud-graph 0.1.0`.
- Instalación: editable (`direct_url` apunta a
  `file:///Users/edoerner/Workspace/reference-gen-fraud-graph`).
- Python del entorno: `3.12.13`.

Esto coincide con el commit y la versión auditados. No se detectó divergencia
entre el generador instalado y la copia de referencia.

### 2.3 Informe de auditoría utilizado

El informe esperado en el repositorio de referencia,
`reference-gen-fraud-graph/reports/synthetic_data_generator_parameter_audit.md`,
**no existe**. La copia disponible está en el repositorio principal:

`reports/synthetic_data_generator_parameter_audit.md`

La copia fue verificada como la auditoría completada:

- Fecha: 2026-12-14.
- Declara explícitamente que no modificó el generador, datasets ni ejecutó
  generaciones.
- Cubre el commit `8665b9e` / versión `0.1.0`.
- Incluye inventario de parámetros, limitaciones no configurables, tres
  escenarios y diseño experimental hasta la recomendación final.
- Estado Git: actualmente **untracked** (`??`), por lo que debe versionarse o
  gestionarse explícitamente si se desea conservar como evidencia formal.

---

## 3. Configuración actual de `generated_v1` y `generated_v2`

### 3.1 `generated_v1`

Configuración documentada y reproducible:

```bash
gen-fraud-graph \
  --scale 0.0001 \
  --provider fake \
  --output data/raw/generated_v1 \
  --workers 1 \
  --format csv \
  --hardness low
```

Equivalente wrapper:

```bash
python src/data_generation/generate_dataset.py --verify
```

Parámetros efectivos:

| Parámetro | Valor |
|---|---:|
| `scale_factor` | `0.0001` |
| `num_accounts` | `1,000` |
| `num_transactions` | `9,000` normales |
| `num_fraud_rings` | `10` auto |
| `fraud_ring_depth_range` | `(4, 7)` |
| `hardness` | `low` |
| `amount_jitter` | `0.0` |
| `ring_overlap` | `0.0` |
| `decoy_ratio` | `0.0` |
| `embedding_provider` | `fake` |
| `embedding_dim` | `768` |
| `workers` / `batches_per_worker` | `1` / `1` |
| `output_format` | `csv` |

Conteos observados en disco: 1,000 cuentas; 9,000 transacciones normales;
10 casos de fraude; 54 transacciones fraudulentas en la copia actual
(`wc -l` incluye encabezado). El conteo fraudulento es variable porque depende
de `sum(depth)`.

### 3.2 `generated_v2`

No existe un notebook de generación dedicado a `generated_v2`; el commit
`74eab87` documenta que se regeneró con `--hardness medium`, y
`docs/02_data_engineering.md` §9.1 más `notebooks/00_setup/02_data_processing.ipynb`
confirman la versión procesada. La configuración efectiva inferida es:

| Parámetro | Valor inferido |
|---|---:|
| `scale_factor` | `0.0001` |
| `num_accounts` | `1,000` |
| `num_transactions` | `9,000` normales |
| `num_fraud_rings` | `10` auto |
| `fraud_ring_depth_range` | `(4, 7)` |
| `hardness` | `medium` |
| `amount_jitter` | `0.25` |
| `ring_overlap` | `0.25` |
| `decoy_ratio` | `0.5` |
| `embedding_provider` | `fake` |
| `workers` / `batches_per_worker` | `1` / `1` |
| `output_format` | `csv` |

Evidencia en disco:

- `accounts/accounts_0_0.csv`: 1,000 filas.
- `transactions/transactions_0_0.csv`: 9,000 filas.
- `fraud/transactions_fraud.csv`: 58 filas.
- `fraud/fraud_cases.csv`: 10 filas.
- `transactions/transactions_decoy.csv`: 24 filas.

La presencia de un único shard por fase es consistente con `workers=1` y
`batches_per_worker=1`, aunque el comando exacto de generación no está
versionado.

---

## 4. Cómo se invoca actualmente el generador

### 4.1 Wrapper versionado

El proyecto no llama directamente al CLI en los notebooks de generación; usa
`src/data_generation/generate_dataset.py`, que construye
`gen_fraud_graph.config.Config` y ejecuta `FraudGraphGenerator(cfg).run()`.

Flags expuestos por el wrapper:

- `--scale`
- `--provider`
- `--output`
- `--workers`
- `--batches`
- `--format`
- `--fraud-rings`
- `--hardness`
- `--force`
- `--verify`

El wrapper añade una protección para no sobrescribir un directorio de salida
no vacío y, con `--verify`, ejecuta `verify_fraud_patterns`.

### 4.2 Notebook de generación

`notebooks/00_setup/01_data_generation.ipynb` está orientado a `generated_v1`:

- Verifica `gen_fraud_graph.__version__`.
- Muestra un `Config` de preview.
- Ejecuta el wrapper con defaults de `generated_v1`.
- Regenera **en sitio** `data/raw/generated_v1/` usando `--force`.
- Valida conteos contra `EXPECTED_COUNTS_V1`.

No existe actualmente un notebook equivalente para `generated_v2` ni para
`generated_v3`.

### 4.3 Procesamiento

`src/preprocessing/build_processed.py` acepta `--raw-dir` y `--output-dir`, e
ingiere opcionalmente `transactions/transactions_decoy.csv`. No obstante,
tiene dos restricciones importantes para este plan:

- Espera exactamente `1,000` cuentas y `9,000` transacciones normales
  (`EXPECTED_ACCOUNTS`, `EXPECTED_NORMAL_TX`).
- Lee solo `accounts_0_0.csv` y `transactions_0_0.csv`; no concatena shards
  `accounts_<worker>_<batch>.csv` o `transactions_<worker>_<batch>.csv`.

Por tanto, los experimentos deben usar `workers=1` y `batches_per_worker=1`
para conservar compatibilidad con la capa procesada actual. E2
(`scale_factor=0.001`) además requiere adaptar o evitar `build_processed.py`,
porque generará 10,000 cuentas y 90,000 transacciones normales.

---

## 5. Incompatibilidades y restricciones detectadas

| # | Hallazgo | Impacto en `generated_v3` |
|---:|---|---|
| 1 | El informe de auditoría no está en `reference-gen-fraud-graph`; la copia válida está en el repo principal y está untracked. | Formalizar/commitear el informe si se usará como evidencia. |
| 2 | `generated_v2` no tiene comando de generación versionado; solo se infiere por commit/docs/datos. | Registrar el comando/config exacta de cada experimento antes de ejecutar. |
| 3 | El wrapper no expone `fraud_ring_depth_range`, `embedding_dim`, `compress` ni `skip_accounts`. | E4 requiere API Python o extender el wrapper en el repo principal. |
| 4 | `build_processed.py` está acoplado a `scale_factor=0.0001` y a un único shard. | E2 no puede procesarse sin cambios; todos los experimentos deben usar `workers=1`, `batches=1`. |
| 5 | No existe seed global en `gen-fraud-graph 0.1.0`. | Las corridas no son bit a bit reproducibles; métricas deben interpretarse como una muestra. |
| 6 | Timestamps y descripciones están hardcodeados por clase. | Ningún experimento E1–E4 elimina esas filtraciones. |
| 7 | Montos normales son U(10,500); fraude/decoy usan centinela 9,999 con jitter acotado. | Incluso `hardness=high` mantiene separación de montos. |
| 8 | Decoys usan cuentas consecutivas y timestamps/descripciones propios. | Siguen siendo detectables por estructura/ID aunque E1–E4 aumenten realismo parcial. |
| 9 | `gen-fraud-graph` no está en `requirements.txt`; se instala manualmente como editable desde la copia externa. | Un entorno nuevo requiere reinstalar el paquete antes de generar. |
| 10 | Las versiones instaladas (`numpy 2.5.5`, `pandas 3.1.1`, `tqdm 4.70.1`) cumplen los mínimos del generador, pero no existe lockfile completo para el editable install. | Registrar versiones y commit al ejecutar; evitar asumir reproducibilidad futura. |

No se detectaron incompatibilidades de versión que impidan ejecutar los
experimentos con el entorno actual.

---

## 6. Diseño común de los experimentos

### 6.1 Baseline

Usar `data/raw/generated_v2` como baseline principal:

- `hardness=medium`
- `scale_factor=0.0001`
- `num_fraud_rings=10` auto
- `fraud_ring_depth_range=(4,7)`
- 9,000 normales + 58 fraude + 24 decoy en la copia actual.

No sobrescribir `generated_v1` ni `generated_v2`.

### 6.2 Parámetros fijos para E1–E4

| Parámetro | Valor común |
|---|---|
| `embedding_provider` | `fake` |
| `embedding_dim` | `768` default |
| `output_format` | `csv` |
| `compress` | `false` |
| `workers` | `1` |
| `batches_per_worker` | `1` |
| `amount_jitter` override | **No usar** |
| Post-procesamiento de timestamps/descripciones | **Fuera de alcance** |
| Directorios de salida | `data/raw/generated_v3_e1` … `generated_v3_e4` |

Se excluye explícitamente el override de `cfg.amount_jitter` porque la
auditoría lo clasifica como zona gris: no requiere editar archivos del
generador, pero rompe la semántica del preset `hardness` y no está soportado
por CLI ni wrapper.

### 6.3 Convención de nomenclatura

- Experimentos: `data/raw/generated_v3_e1`, `generated_v3_e2`,
  `generated_v3_e3`, `generated_v3_e4`.
- Dataset final, solo después de seleccionar configuración:
  `data/raw/generated_v3`.
- No reutilizar `generated_v1` ni `generated_v2` como salida experimental.

---

## 7. Experimentos E1–E4

### E1 — Aislar el preset `hardness`

**Objetivo:** medir el efecto de pasar de `medium` a `high` sin cambiar
escala, número de anillos ni profundidad.

**Parámetros completos:**

```python
Config(
    scale_factor=0.0001,
    num_fraud_rings=None,          # auto -> 10
    fraud_ring_depth_range=(4, 7),
    hardness="high",               # jitter 0.5, overlap 0.5, decoy_ratio 1.0
    embedding_provider="fake",
    embedding_dim=768,
    workers=1,
    batches_per_worker=1,
    output_format="csv",
    output_dir="data/raw/generated_v3_e1",
)
```

Valores derivados esperados:

- 1,000 cuentas.
- 9,000 transacciones normales.
- 10 anillos.
- 10 ciclos decoy (`round(10 * 1.0)`).
- Rango fraudulento esperado aproximado: `[4,999.5, 14,998.5]`.

**Implementación sugerida:** wrapper CLI.

```bash
python src/data_generation/generate_dataset.py \
  --scale 0.0001 \
  --provider fake \
  --output data/raw/generated_v3_e1 \
  --workers 1 \
  --batches 1 \
  --format csv \
  --hardness high \
  --verify
```

**Dependencias:** entorno `.venv` actual; `gen-fraud-graph 0.1.0` editable;
wrapper existente; `verify_fraud_patterns`.

**Riesgos:**

- Los montos siguen separados del tráfico normal.
- Timestamps y descripciones permanecen perfectamente asociados a clase.
- `ring_overlap=0.5` y `decoy_ratio=1.0` son estocásticos; una sola corrida
  puede producir solapamiento/decoys atípicos.
- La salida procesa correctamente con `build_processed.py` porque mantiene
  escala y un solo shard.

**Métricas específicas:**

- ΔAUC de `amount` fraud-vs-normal y fraud-vs-decoy vs `generated_v2`.
- Porcentaje de montos fraude dentro del rango normal `[10,500]`.
- Número de decoys y proporción normal/fraude/decoy.
- Cuentas compartidas entre `involved_accounts`.
- Verificación de que timestamps/descripciones no cambian.

---

### E2 — Aislar la escala

**Objetivo:** medir el efecto de aumentar el volumen normal 10× sin cambiar
`hardness`, número de anillos ni profundidad.

**Parámetros completos:**

```python
Config(
    scale_factor=0.001,
    num_fraud_rings=None,          # auto -> max(10, 1) = 10
    fraud_ring_depth_range=(4, 7),
    hardness="medium",             # igual que generated_v2
    embedding_provider="fake",
    embedding_dim=768,
    workers=1,
    batches_per_worker=1,
    output_format="csv",
    output_dir="data/raw/generated_v3_e2",
)
```

Valores derivados esperados:

- 10,000 cuentas.
- 90,000 transacciones normales.
- 10 anillos.
- 5 ciclos decoy (`round(10 * 0.5)`).
- Tamaño estimado del CSV de transacciones: aproximadamente 10× `generated_v2`
  por la columna `embedding`; previsto del orden de ~1.3 GB sin comprimir.

**Implementación sugerida:** wrapper CLI.

```bash
python src/data_generation/generate_dataset.py \
  --scale 0.001 \
  --provider fake \
  --output data/raw/generated_v3_e2 \
  --workers 1 \
  --batches 1 \
  --format csv \
  --hardness medium \
  --verify
```

**Dependencias:** mismo entorno; mayor almacenamiento temporal y tiempo de
procesamiento; análisis directamente sobre CSV o adaptación previa de
`build_processed.py`.

**Riesgos:**

- `build_processed.py` fallará por esperar 1,000 cuentas y 9,000 txs
  normales.
- El número de anillos sigue siendo 10, por lo que la prevalencia de fraude
  baja, pero la topología inyectada no se vuelve más compleja.
- El grafo normal sigue siendo homogéneo y uniforme.
- El archivo CSV será mucho mayor por embeddings serializados.
- Si se usa `workers>1`, aparecerán múltiples shards y la ingesta actual solo
  leería `*_0_0.csv`; por eso se fija `workers=1`.

**Métricas específicas:**

- Prevalencia normal/fraude/decoy.
- Grados de cuenta y entropía de actividad antes/después de escalar.
- Concentración top-k de contrapartes.
- ΔAUC de `amount` y métricas temporales/descriptivas para confirmar que no
  cambian por escala.
- Tiempo de generación, tamaño en disco y memoria de lectura.

---

### E3 — Aislar la densidad de patrones

**Objetivo:** medir el efecto de triplicar el número de anillos manteniendo
escala, `hardness` y rango de profundidad.

**Parámetros completos:**

```python
Config(
    scale_factor=0.0001,
    num_fraud_rings=30,
    fraud_ring_depth_range=(4, 7),
    hardness="medium",             # igual que generated_v2
    embedding_provider="fake",
    embedding_dim=768,
    workers=1,
    batches_per_worker=1,
    output_format="csv",
    output_dir="data/raw/generated_v3_e3",
)
```

Valores derivados esperados:

- 1,000 cuentas.
- 9,000 transacciones normales.
- 30 anillos.
- 15 ciclos decoy (`round(30 * 0.5)`).
- Más oportunidades de `ring_overlap=0.25`, pero el mecanismo sigue siendo
  probabilístico.

**Implementación sugerida:** wrapper CLI.

```bash
python src/data_generation/generate_dataset.py \
  --scale 0.0001 \
  --provider fake \
  --output data/raw/generated_v3_e3 \
  --workers 1 \
  --batches 1 \
  --format csv \
  --fraud-rings 30 \
  --hardness medium \
  --verify
```

**Dependencias:** wrapper existente; `verify_fraud_patterns`; espacio similar
a `generated_v2` (~130 MB).

**Riesgos:**

- La cantidad total de cuentas necesarias para anillos sigue siendo baja
  (~165 esperadas, máximo 210 con depth 7), por lo que el generador no debería
  fallar por falta de cuentas.
- Más patrones aumentan la prevalencia y pueden hacer la detección más fácil
  si el modelo usa topología obvia; el experimento busca medir eso, no asumirlo.
- Los decoys también aumentan a 15 ciclos, lo que puede confundir métricas de
  “hard negatives” si no se separa `source_type=decoy`.
- El notebook de procesamiento actual tiene checks que asumen 10 casos; para
  E3 debe parametrizarse o analizarse raw/processed con validación manual.

**Métricas específicas:**

- Número y distribución de `depth` en `fraud_cases.csv`.
- Cuentas compartidas entre patrones y tamaño de componentes conexas del
  grafo de intersección de anillos.
- Tasa de decoys por anillo y detectabilidad estructural de decoys.
- Prevalencia fraudulenta y recall/precisión de heurísticas simples si se
  implementan después.
- Comparación de entropía/grado de red vs baseline.

---

### E4 — Aislar la heterogeneidad de profundidad

**Objetivo:** medir el efecto de ampliar `fraud_ring_depth_range` de `(4,7)` a
`(3,12)` sin cambiar escala, número de anillos ni `hardness`.

**Parámetros completos:**

```python
Config(
    scale_factor=0.0001,
    num_fraud_rings=None,          # auto -> 10
    fraud_ring_depth_range=(3, 12),
    hardness="medium",             # igual que generated_v2
    embedding_provider="fake",
    embedding_dim=768,
    workers=1,
    batches_per_worker=1,
    output_format="csv",
    output_dir="data/raw/generated_v3_e4",
)
```

Valores derivados esperados:

- 1,000 cuentas.
- 9,000 transacciones normales.
- 10 anillos.
- 5 ciclos decoy, ahora también con profundidad variable en `[3,12]`.
- Mayor varianza en tamaño de patrones y en cantidad de txs fraudulentas.

**Implementación sugerida:** API Python, porque el wrapper y el CLI oficial no
exponen `fraud_ring_depth_range`.

Ejemplo de ejecución futura desde la raíz del repo, con `.venv` activado:

```python
from gen_fraud_graph import FraudGraphGenerator
from gen_fraud_graph.config import Config
from gen_fraud_graph.verify import verify_fraud_patterns

cfg = Config(
    scale_factor=0.0001,
    num_fraud_rings=None,
    fraud_ring_depth_range=(3, 12),
    hardness="medium",
    embedding_provider="fake",
    workers=1,
    batches_per_worker=1,
    output_format="csv",
    output_dir="data/raw/generated_v3_e4",
)

FraudGraphGenerator(cfg).run()

ok = verify_fraud_patterns(
    "data/raw/generated_v3_e4/fraud/fraud_cases.csv",
    "data/raw/generated_v3_e4",
)
if not ok:
    raise RuntimeError("Fraud-pattern verification failed.")
```

**Dependencias:** mismo generador editable; API pública `Config`; llamada
manual a `verify_fraud_patterns` o extensión futura del wrapper.

**Riesgos:**

- `fraud_ring_depth_range` también controla la profundidad de los decoys; no
  se pueden variar por separado.
- Solo hay 10 anillos, por lo que la muestra de profundidades será pequeña y
  aleatoria.
- El parámetro no está disponible en CLI/wrapper; una implementación
  desprolija podría derivar en edición del generador o monkey-patching, ambos
  fuera del enfoque recomendado.
- Sigue siendo imposible eliminar timestamps/descripciones hardcodeados.

**Métricas específicas:**

- Distribución de `depth`: mínimo, máximo, media, varianza, histograma.
- Relación entre profundidad y tamaño de `involved_accounts`.
- Número de cuentas únicas involucradas en fraude y solapamiento entre
  patrones.
- Comparación de métricas de grafo para anillos pequeños vs grandes.
- Efecto sobre prevalencia fraudulenta por corrida.

---

## 8. Métricas de evaluación comunes

Las métricas deben calcularse por experimento y compararse contra
`generated_v2` en términos relativos. No usar umbrales arbitrarios de “bueno”
antes de ver los resultados.

### 8.1 Integridad y metadatos

- Archivos esperados presentes:
  - `accounts/accounts_0_0.csv`
  - `transactions/transactions_0_0.csv`
  - `fraud/transactions_fraud.csv`
  - `fraud/fraud_cases.csv`
  - `transactions/transactions_decoy.csv` cuando `decoy_ratio > 0`
- Conteos de filas vs configuración esperada.
- `verify_fraud_patterns` = `True`.
- IDs de transacciones únicos y disjuntos entre fuentes.
- Referencias `src_id`/`dst_id` válidas contra `accounts`.
- `sum(fraud_cases.depth) == len(transactions_fraud.csv)`.
- Registro de versión, commit, comando/config, fecha y checksums.

### 8.2 Montos

Por `source_type` (`normal`, `fraud`, `decoy`):

- Mediana, media, p5, p95, mínimo, máximo.
- Porcentaje de txs fraude dentro del rango normal `[10,500]`.
- Porcentaje de decoys dentro del rango normal.
- AUC univariado de `amount` para fraude vs normal y fraude vs decoy.
- Interpretación: AUC cercano a 0.5 indica monto poco informativo; valores
  altos indican filtración persistente.

### 8.3 Tiempo

- Número de timestamps únicos totales y por clase.
- Tabla cruzada `source_type × timestamp`.
- AUC/accuracy de un clasificador que use solo `timestamp`.
- Resultado esperado en E1–E4: sin cambio; sirve para documentar limitación
  estructural.

### 8.4 Descripciones

- Vocabulario por clase.
- Intersección/Jaccard entre descripciones de normal, fraude y decoy.
- Número de descripciones exclusivas por clase.
- AUC/accuracy usando solo `description`.
- Resultado esperado: separación perfecta; evidencia de filtración
  estructural.

### 8.5 Cuentas y actividad

- Transacciones por cuenta: media, varianza, máximo, cuartiles.
- Entropía de la distribución de actividad.
- Grado de entrada/salida y concentración top-k de contrapartes.
- Comparación específica para E2: verificar si escalar cambia la homogeneidad
  del grafo normal.

### 8.6 Red y patrones de fraude

- Número de casos, distribución de `depth`, distribución de
  `involved_accounts`.
- Número de cuentas únicas en fraude y frecuencia de reutilización entre
  patrones.
- Grafo de intersección de anillos: componentes conexas y tamaño máximo.
- Número de decoys, profundidad de decoys y detectabilidad por IDs
  consecutivos.
- Proporciones `normal / fraud / decoy`.
- Si más adelante se implementan detectores, usar
  `gen-fraud-graph-evaluate` para métricas account-level y ring-level.

### 8.7 Reproducibilidad estadística

- Como no hay seed, cada experimento produce una muestra aleatoria.
- Si el presupuesto lo permite, repetir E1 una segunda vez para estimar
  varianza del preset `high`; no repetir todos los experimentos salvo que E1
  muestre varianza alta.
- Registrar diferencias esperadas por azar: conteo fraudulento, decoys,
  solapamiento de anillos y embeddings `fake`.

---

## 9. Dependencias y prerrequisitos

Antes de ejecutar cualquier experimento:

1. Confirmar `.venv` activo y `gen_fraud_graph.__version__ == "0.1.0"`.
2. Confirmar que el editable install apunta a
   `~/Workspace/reference-gen-fraud-graph`.
3. Confirmar `git -C ~/Workspace/reference-gen-fraud-graph rev-parse HEAD`
   = `8665b9e`.
4. No modificar archivos dentro de `reference-gen-fraud-graph`.
5. Crear directorios de salida nuevos; no usar `--force` sobre datasets
   existentes.
6. Para E4, usar la API pública `Config`; no hacer monkey-patching.
7. Decidir si el análisis se hará sobre CSV raw o si se adaptará
   `build_processed.py` para nuevos conteos/shards.

Dependencias de software ya presentes:

- Python `3.12.13`
- `numpy 2.5.5`
- `pandas 3.1.1`
- `tqdm 4.70.1`
- `duckdb 2.0.1`
- `pyarrow 26.0.1`
- `pytest 9.2.0`

No se requieren dependencias nuevas para E1–E4. Para AUC puede implementarse
Mann-Whitney/rank AUC con `numpy`/`pandas`; no es necesario añadir scikit-learn
solo para este plan.

---

## 10. Riesgos globales

1. **Filtraciones invariantes:** timestamps y descripciones seguirán
   permitiendo separación perfecta por clase.
2. **Separación de montos:** incluso con `hardness=high`, fraude/decoy siguen
   en un rango mucho mayor que el normal.
3. **Decoys detectables:** usan IDs consecutivos y tienen timestamp/
   descripción propios.
4. **Grafo homogéneo:** las transacciones normales son pares uniformes; no
   aparecen hubs, comunidades ni actividad realista.
5. **Fraude sobre cuentas aleatorias:** los anillos no se construyen sobre
   cuentas con actividad previa.
6. **Irreproducibilidad parcial:** anillos, decoys y embeddings `fake` no
   tienen seed.
7. **Acoplamiento del preprocessing:** cualquier escala distinta de
   `0.0001` o cualquier `workers>1` requiere cambios fuera del generador.
8. **Tamaño de datos:** E2 será aproximadamente 10× el tamaño de v2 por
   embeddings; conviene excluir embeddings de métricas y procesados.
9. **Interpretación:** los resultados describen el comportamiento del
   generador, no fraude real.

---

## 11. Criterios de decisión para seleccionar `generated_v3`

Después de ejecutar E1–E4 y calcular las métricas:

- **Elegir E1** si se prioriza el menor cambio posible y compatibilidad total
  con el pipeline actual.
- **Elegir E2** si se prioriza prevalencia/volumen realista, aceptando adaptar
  preprocessing y análisis raw.
- **Elegir E3** si el objetivo principal es aumentar densidad de patrones y
  negativos difíciles.
- **Elegir E4** si el objetivo principal es heterogeneidad estructural de
  patrones.
- **No elegir por métricas invariantes:** timestamps y descripciones deben
  reportarse como limitaciones, no como evidencia de mejora.
- **Combinación final:** si los resultados muestran que varios factores
  ayudan, la configuración final de `generated_v3` puede combinar escala,
  `hardness=high`, más anillos y rango de profundidad; eso sería una decisión
  posterior al análisis, no uno de los experimentos aislados E1–E4.

Recomendación operativa: ejecutar primero E1–E4, generar métricas
comparativas, y solo entonces crear `data/raw/generated_v3` con la
configuración ganadora. Actualizar `build_processed.py`, tests y docs en un
paso separado si la configuración final rompe los supuestos actuales.

---

## 12. Archivos inspeccionados

### Repositorio principal

- `README.md`
- `requirements.txt`
- `.python-version`
- `.gitignore`
- `src/data_generation/generate_dataset.py`
- `src/preprocessing/build_processed.py`
- `docs/data_generation.md`
- `docs/01_data_generation.md`
- `docs/02_data_engineering.md`
- `notebooks/00_setup/00_environment_validation.ipynb`
- `notebooks/00_setup/01_data_generation.ipynb`
- `notebooks/00_setup/02_data_processing.ipynb`
- `tests/test_data_quality.py`
- `reports/synthetic_data_generator_parameter_audit.md`
- `reports/week_03_descriptive_analytics.md`
- `reports/week_04_jornada_01_association_analysis.md`
- Estructura y conteos de `data/raw/generated_v1` y `data/raw/generated_v2`

### Repositorio generador

- `pyproject.toml`
- `CHANGELOG.md`
- `README.md`
- `src/gen_fraud_graph/config.py`
- `src/gen_fraud_graph/cli.py`
- `src/gen_fraud_graph/generator.py`
- `src/gen_fraud_graph/typologies.py`
- `src/gen_fraud_graph/evaluate.py`
- `src/gen_fraud_graph/verify.py`

---

## 13. Resultado de la inspección

- El informe de auditoría correcto está en
  `synthetic-fraud-analytics/reports/synthetic_data_generator_parameter_audit.md`,
  no en el repositorio de referencia.
- El generador instalado es exactamente `gen-fraud-graph 0.1.0` editable desde
  `reference-gen-fraud-graph` en commit `8665b9e` / tag `v0.1.0`.
- `generated_v1` tiene configuración documentada; `generated_v2` está
  documentada de forma indirecta como `hardness=medium` sobre la misma escala.
- Las principales incompatibilidades no son de versión, sino de cobertura del
  wrapper, supuestos fijos de preprocessing, ausencia de seed y filtraciones
  hardcodeadas del generador.
