# Week 4 — Jornada 2: Auditoría de datos para inferencia estadística

**Proyecto:** 2026 Data Science Starter Kit — Fraud Analytics
**Notebook:** `notebooks/02_diagnostic/02_statistical_inference_data_audit.ipynb`
**Dataset:** `generated_v3` (E5 combo: `hardness=medium`,
`num_fraud_rings=30`, `fraud_ring_depth_range=(3,12)`)
**Commit base:** `5ad4ded` (rama `main`, working tree limpio al inicio)
**Alcance:** inspección y preparación metodológica. **No se ejecutaron
pruebas de hipótesis** ni se modificaron datos, pipelines ni dependencias.

---

## 1. Resumen ejecutivo

- El dataset canónico `generated_v3` contiene **1.000 cuentas**, **9.310
  transacciones** (9.000 normales / 189 fraude / 121 decoy) y **30 casos de
  fraude** (`cycle`, Σ `depth` = 189).
- La integridad referencial es perfecta: PKs únicos, 0 nulos, 0 duplicados,
  100% de `src_id`/`dst_id` válidos, sin auto-lazos, `tx_id` disjuntos por
  fuente.
- **El antecedente "58 aristas de fraude" corresponde a `generated_v1`**
  (10 patrones, 58 aristas), no a v3. En v3 hay **189 aristas en 30
  patrones**; 180 cuentas únicas participan y **8 cuentas aparecen en más
  de un patrón** (una en 3).
- La correspondencia `transactions_fraud` ↔ `fraud_cases` **no es una FK
  declarada**: se verificó un mapeo **posicional exacto** (bloques
  consecutivos de `depth` filas por caso; cada arista une cuentas
  consecutivas de `involved_accounts`, con arista de cierre).
- Los ciclos **decoy no tienen tabla de casos**: se infirieron **15 ciclos**
  por aristas de cierre estructurales (cuentas consecutivas).
- **La independencia está comprometida**: las 189 tx de fraude se agrupan
  en 30 ciclos (tamaño efectivo ≈ 30, no 189); las 121 decoy en 15 ciclos;
  las normales comparten nodos (~18 tx/cuenta). A nivel cuenta, las
  observaciones son casi independientes salvo las 8 cuentas compartidas.
- `amount` separa las clases inyectadas del tráfico normal de forma
  **perfecta y trivial** (bandas disjuntas); fraude y decoy son
  **indistinguibles por monto** (~98% de solapamiento). `timestamp` y
  `description` son **colineales perfectos con la clase** (Cramér's V = 1,
  verificado en Jornada 1) → usarlos como evidencia es circular.
- **`scipy` y `statsmodels` NO están instalados** en `.venv` (consistente
  con Jornada 1). Cualquier prueba de la siguiente etapa requiere
  implementación manual o autorización para instalar dependencias.
- Las variables exógenas de cuenta (`balance`, `risk_score`) son controles
  negativos esperados (generadas uniformes, sin señal de clase).

---

## 2. Estado del repositorio

| Aspecto | Valor |
|---|---|
| Rama | `main` |
| Estado | clean, up to date con `origin/main` |
| HEAD | `5ad4ded` |
| Estructura | `data/{raw,processed}`, `src/{data_generation,preprocessing}`, `notebooks/{00_setup,01_descriptive,02_diagnostic}`, `reports/`, `docs/`, `tests/` |
| Versiones de datos | `generated_v1`, `generated_v2`, `generated_v3` coexisten en `data/raw/`; **v3 es el canónico** (`build_processed.py` apunta a él) |
| Capa procesada | `data/processed/{accounts,transactions,fraud_cases}.parquet` + `fraud_analytics.duckdb` |

### Localización de los archivos esperados

Los cuatro archivos citados en la tarea **existen pero en subdirectorios**,
no directamente en `generated_v3/`:

```
data/raw/generated_v3/
├── accounts/accounts_0_0.csv              (1.000 × 5)
├── transactions/transactions_0_0.csv      (9.000 × 7)
├── transactions/transactions_decoy.csv    (121 × 7)   ← presente en v3 y v2
└── fraud/
    ├── transactions_fraud.csv             (189 × 7)
    └── fraud_cases.csv                    (30 × 5)
```

`transactions_decoy.csv` **no existe en v1** (hardness=low ⇒
`decoy_ratio=0`); existe en v2 y v3 (hardness=medium ⇒ `decoy_ratio=0.5`).

### Contexto de semanas anteriores utilizado

- `src/data_generation/generate_dataset.py`: wrapper versionado sobre
  `gen-fraud-graph 0.1.0`; v3 = E5 (`hardness=medium`, 30 rings, depth
  (3,12)).
- `src/preprocessing/build_processed.py`: valida unicidad, FK y consolida
  `source_type`/`is_fraud`; **descarta `embedding`**.
- `reports/week_04_jornada_01_association_analysis.md` y
  `reports/project_status_handover.md`: resultados de asociaciones
  (V=1 en `timestamp`/`description`, AUC≈1 en `amount`, circularidad de
  agregados por cuenta, recomendación de split por grupos).
- `docs/data_generation.md`, `docs/01_data_generation.md`: semántica del
  generador.
- Código fuente del generador (`reference-gen-fraud-graph`, editable
  install, commit `8665b9e`): `typologies.py`, `generator.py`, `config.py`
  — confirma orden posicional de aristas, jitter de montos, overlap de
  anillos y decoys.

---

## 3. Inventario de archivos

| Archivo | Filas × Cols | Tamaño aprox. | Rol |
|---|---:|---:|---|
| `accounts/accounts_0_0.csv` | 1.000 × 5 | 48 KB | nodos cuenta |
| `transactions/transactions_0_0.csv` | 9.000 × 7 | 134 MB | aristas normales |
| `transactions/transactions_decoy.csv` | 121 × 7 | 1,8 MB | aristas decoy |
| `fraud/transactions_fraud.csv` | 189 × 7 | 2,8 MB | aristas fraude |
| `fraud/fraud_cases.csv` | 30 × 5 | 2 KB | casos declarados |
| `data/processed/*.parquet` + `.duckdb` | 1.000 / 9.310 / 30 | — | capa analítica |

El peso lo domina `transactions_0_0.csv` por la columna `embedding`
(768 floats por fila, provider `fake` = vectores aleatorios sin señal).

---

## 4. Estructura y descripción de cada tabla

### 4.1 `accounts` — 1.000 × 5

| Columna | Tipo | Nulos | Cardinalidad | Notas |
|---|---|---:|---:|---|
| `account_id` | str | 0 | 1.000 (PK, único) | `acc_0`…`acc_999` |
| `customer_name` | str | 0 | 1.000 | `Customer_N` determinista |
| `balance` | float64 | 0 | ~1.000 | media 50.619,5 · sd 28.849,7 · [124,05; 99.988,17] · skew −0,07 |
| `risk_score` | float64 | 0 | ~1.000 | media 0,500 · sd 0,292 · [0,001; 0,9999] · skew ≈ 0 |
| `creation_date` | str | 0 | **1** | constante `2023-01-01` |

`balance` y `risk_score` son **generadas uniformes** (`random.uniform` en
`generator.py`): controles negativos naturales. `creation_date` y
`customer_name` no tienen varianza útil.

### 4.2 `transactions` (consolidada) — 9.310 aristas

Esquema raw común a las tres fuentes: `tx_id, src_id, dst_id, amount,
timestamp, description, embedding`. La capa procesada añade `is_fraud` y
`source_type` y elimina `embedding`.

| Columna | Rol | Verificación |
|---|---|---|
| `tx_id` | PK | único en las 9.310; rangos disjuntos: normal `tx_0`–`tx_8999`, fraud `tx_9000`–`tx_9188`, decoy `tx_9189`–`tx_9309` |
| `src_id` / `dst_id` | FK → `accounts.account_id` | 100% válidas; 0 auto-lazos; 0 nulos |
| `amount` | float | normal ~ U(10,500); fraud/decoy ~ 9.999·[0,75;1,25] con jitter |
| `timestamp` | str→datetime | **una sola fecha por fuente**: normal `2024-01-01T10:00:00`, fraud `T12:00:00`, decoy `T13:00:00` |
| `description` | str | 26 descripciones, **disjuntas por clase** (10 normal / 8 fraud / 8 decoy) |
| `source_type` | str (processed) | etiqueta de procedencia — **no es variable predictora**, es la clase |
| `embedding` | str (solo raw) | 768 floats aleatorios; sin señal |

Por fuente (raw):

| Fuente | n | amount: media | sd | min | p5 | mediana | p95 | max | skew |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| normal (`transactions_0_0`) | 9.000 | 254,91 | 141,31 | 10,07 | 33,90 | 254,55 | 476,08 | 499,95 | 0,003 |
| fraud (`transactions_fraud`) | 189 | 9.875,59 | 1.474,28 | 7.514,42 | 7.770,92 | 9.910,66 | 12.066,25 | 12.441,87 | 0,039 |
| decoy (`transactions_decoy`) | 121 | 9.820,36 | 1.432,57 | 7.524,64 | 7.671,62 | 9.724,42 | 12.012,67 | 12.400,98 | −0,003 |

- Bandas: normal [10,07; 499,95] — **disjunta** de injected [7.514; 12.442].
- fraud ⊂ rango decoy: 100% de las tx fraud caen dentro del rango decoy
  (rango decoy [7.524,64; 12.400,98]); **97,9% del rango fraud está
  contenido en el decoy** → `amount` no separa fraude de decoy.
- `amount` normal ≈ uniforme (skew≈0); fraud/decoy ≈ uniforme sobre la
  banda jittered (skew≈0).

### 4.3 `fraud_cases` — 30 × 5

| Columna | Tipo | Notas |
|---|---|---|
| `pattern_id` | str | PK `pat_0`…`pat_29` |
| `start_acc_id` | str | = `involved_accounts.split('|')[0]` (verificado 30/30) |
| `pattern_type` | str | `cycle` en los 30 casos |
| `depth` | int | 3–12; media 6,3; **Σ = 189 = filas de `transactions_fraud`** |
| `involved_accounts` | str | cuentas separadas por `\|`, **en orden del ciclo**; len = depth |

`fraud_cases` es la **única tabla con casos declarados**; no existe
equivalente para decoy.

### 4.4 Función de cada tabla en el dataset

- `accounts`: población de nodos; atributos estáticos (controles
  negativos) y saldo/riesgo.
- `transactions_0_0`: tráfico legítimo de fondo (ruido).
- `transactions_fraud` + `fraud_cases`: patrones inyectados de
  legitimación (ciclos de alto valor).
- `transactions_decoy`: ciclos legítimos de alto valor diseñados para
  parecerse al fraude en topología y monto (hardness=medium).
- `data/processed`: capa analítica consolidada con etiquetas de
  procedencia.

---

## 5. Unidades de observación y relaciones

### 5.1 Grafo de relaciones

```
accounts.account_id ──< transactions.src_id / dst_id   (FK, 100% válidas)
accounts.account_id ──< fraud_cases.involved_accounts  (lista '|', sin FK formal)
fraud_cases.pattern_id ──~ transactions_fraud.tx_id    (SIN FK: mapeo posicional)
transactions_decoy ──~ (ninguna tabla de casos)
```

### 5.2 Correspondencia fraude ↔ casos (verificada)

`transactions_fraud.csv` **no contiene `pattern_id`**. Verificación
ejecutada (coincide con `typologies.py::FraudRingGenerator.generate`):

- Las filas de fraude son **bloques consecutivos** de `depth` filas por
  caso, en orden `pat_0…pat_29`.
- Dentro del bloque `k`, la arista va de `involved_accounts[k]` →
  `involved_accounts[k+1 mod depth]` (incluye la arista de cierre).
- **Resultado: coincidencia exacta en las 189/189 aristas**; las 189
  filas quedaron consumidas; `start_acc_id == involved_accounts[0]` en
  30/30 casos.

Implicación: cualquier análisis a nivel patrón puede etiquetar cada tx de
fraude con su `pattern_id` por posición (offsets acumulados de `depth`).

### 5.3 Cuentas compartidas entre patrones

| Métrica | Valor |
|---|---:|
| Patrones | 30 |
| Membresías totales (Σ depth) | 189 |
| Cuentas únicas en `involved_accounts` | **180** |
| Cuentas en >1 patrón | **8** (`acc_177` ×3; `acc_112, acc_886, acc_268, acc_755, acc_347, acc_763, acc_757` ×2) |
| Patrones afectados por solapamiento | 11 de 30 |
| Endpoints de tx fraude == `involved_accounts` | sí (180 = 180) |
| Tx fraude por cuenta | min 2 · máx 6 · media 2,1 |

Coincide con `ring_overlap=0.25` del preset `medium`. **El antecedente
"58 aristas / cuentas compartidas" es de `generated_v1`** (hardness=low,
10 patrones, 58 aristas, rings disjuntos); en v3 la estructura es 189
aristas / 30 patrones con 8 cuentas compartidas. Documentada la
diferencia.

### 5.4 Ciclos decoy (inferidos)

Sin tabla de casos, los ciclos decoy se segmentan por **aristas de cierre**
(`dst_id` numérico < `src_id`, porque cada ciclo recorre cuentas
consecutivas `acc_k…acc_{k+d-1}` y cierra al primero):

- **15 ciclos** detectados (= `round(30 × 0.5)` = `decoy_ratio` esperado).
- Todos los bloques son ciclos limpios: cuentas consecutivas crecientes +
  cierre a la primera cuenta.
- Profundidades: [9, 8, 11, 9, 4, 11, 12, 11, 11, 8, 3, 10, 4, 5, 5] →
  Σ = 121 = filas decoy. ✔
- 103 cuentas únicas en decoy; **27 cuentas comparten fraude y decoy**;
  76 solo decoy; 153 solo fraude; 744 ninguna.

### 5.5 Grupos a nivel cuenta (n = 1.000)

| Grupo | n | Definición |
|---|---:|---|
| `normal_only` | 744 | sin aristas fraud ni decoy |
| `fraud_only` | 153 | ∈ `involved_accounts`, ∉ decoy |
| `decoy_only` | 76 | ∈ endpoints decoy, ∉ fraude |
| `fraud_and_decoy` | 27 | en ambos |

"Involucrada en fraude" está **justificada**: `involved_accounts` ≡
endpoints de tx fraude (verificado). "No involucrada" = las 820 restantes.
La comparación fraud-vs-rest es válida; la inclusión del grupo decoy
exige decidir si decoy cuenta como "no fraude" (es legítimo por
construcción, `is_fraud=False`).

---

## 6. Evaluación de independencia

| Nivel | Unidad | n | ¿Independientes? | Evidencia |
|---|---|---:|---|---|
| Transacción | `tx_id` | 9.310 | **No** | 189 fraud en 30 ciclos; 121 decoy en 15 ciclos; normales comparten nodos (~18 endpoints/cuenta, rango 7–31) |
| Patrón | `pattern_id` | 30 | Aproximadamente | ciclos generados independientemente, pero 8 cuentas compartidas enlazan 11 patrones |
| Cuenta | `account_id` | 1.000 | Casi | cada cuenta es un nodo; dependencia diádica vía aristas compartidas y las 8 cuentas multi-patrón |
| Ciclo decoy | bloque inferido | 15 | Aproximadamente | ciclos disjuntos por construcción salvo solapamiento de rangos de cuentas |

**Consecuencias:**

- A nivel transacción, tratar las 189 tx fraud como independientes
  sobrestima la evidencia ~6× (efectivo ≈ 30 patrones).
- A nivel cuenta, el solapamiento es pequeño (8/180 cuentas de fraude)
  pero las métricas de actividad **heredan circularidad** si incluyen las
  propias aristas de fraude (§8).
- No se propone ninguna prueba que asuma independencia sin corrección
  (agregación por patrón, remuestreo por cluster, o exclusión de cuentas
  compartidas como sensibilidad).

---

## 7. Comparabilidad de los grupos

### A. Cuentas involucradas vs no involucradas en fraude

- **Definición justificable**: `in_fraud` = cuenta ∈
  `fraud_cases.involved_accounts` (≡ endpoints de tx fraude).
- **Grupos mutuamente excluyentes** a nivel binario fraud/no-fraud; con 4
  segmentos (normal_only / fraud_only / decoy_only / fraud_and_decoy)
  también son excluyentes.
- **Variables candidatas**: `balance`, `risk_score` (exógenas, varianza
  completa, sin faltantes); métricas de actividad **solo si se recalculan
  excluyendo la fuente fraud** (ver §8); `creation_date`/`customer_name`
  sin varianza → excluidas.
- **Distribuciones**: `balance` y `risk_score` son ~uniformes y simétricas
  (skew ≈ 0); los conteos de actividad son discretos acotados (~9–35 tx);
  los montos por cuenta son **bimodales/extremos** si incluyen fraude.
- **Veredicto**: comparable con precauciones (sensibilidad sin las 8
  cuentas compartidas; métricas de actividad depuradas de circularidad).

### B. Transacciones fraudulentas vs decoy (vs normal)

- **Unidad común**: arista `tx_id` con el mismo esquema → comparables en
  forma.
- **Etiquetas**: `source_type` es procedencia del generador; fraud
  (`is_fraud=True`) y decoy (`is_fraud=False`) comparten banda de monto,
  timestamp distinto (12:00 vs 13:00) y descripciones disjuntas → la
  clase es **reconstruible trivialmente** por `timestamp`/`description`.
- **Variables numéricas comparables**: solo `amount` (las demás columnas
  son IDs o constantes por clase). `embedding` es ruido aleatorio.
- **Repetidos/identificadores compartidos**: tx_id únicos; endpoints
  compartidos masivamente (cada cuenta ~18 endpoints).
- **Dependencias**: clustering por patrón/ciclo (30 y 15 clusters).
- **Veredicto**: la comparación fraud-vs-normal en `amount` es **trivial
  por construcción** (bandas disjuntas, AUC≈1 — ya documentado en
  Jornada 1) y aporta poco; fraud-vs-decoy es el contraste informativo
  pero exige inferencia **agrupada por patrón/ciclo** o agregación a
  nivel ciclo. `timestamp`/`description`/`source_type` no son evidencia.

---

## 8. Variables candidatas

### 8.1 Nivel cuenta (n = 1.000)

| Variable | Media | Mediana | sd | skew | Notas |
|---|---:|---:|---:|---:|---|
| `balance` | 50.619,5 | 50.932,6 | 28.849,7 | −0,07 | uniforme; control negativo |
| `risk_score` | 0,500 | 0,493 | 0,292 | 0,01 | uniforme [0,1]; control negativo |
| `n_tx_total` (todas las fuentes) | ~18,4 | 18 | ~4,6 | — | discreto; leve inflación en grupos con fraude |
| `amount_mean` (todas las fuentes) | — | — | — | — | **circular**: hereda montos fraud (~10⁴) |
| `amount_mean_nofraud` | — | — | — | — | recalculada excluyendo `source_type=='fraud'`; candidata limpia |
| `n_cp_out` / `n_cp_in` | ~9 c/u | — | — | — | contrapartes únicas por dirección |

Medianas por grupo (todas las fuentes, `amount` en USD):

| Grupo | n | balance | risk_score | n_tx | amount_mean | amount_max | n_cp_out+in aprox. |
|---|---:|---:|---:|---:|---:|---:|---:|
| normal_only | 744 | 52.033 | 0,49 | 18 | ~258 | 482 | 18 |
| fraud_only | 153 | 47.319 | 0,56 | 19 | ~9.9k* | 10.849 | 19 |
| decoy_only | 76 | 49.086 | 0,41 | 20 | ~9.9k* | 10.984 | 19 |
| fraud_and_decoy | 27 | 50.602 | 0,39 | 23 | ~11.9k* | 11.710 | 22 |

\* `amount_mean` incluye las aristas inyectadas → **mecánico/circular**;
los grupos con fraude/decoy heredan montos ~10⁴. Excluyendo la fuente
fraud, las medianas de `amount_mean_nofraud` se comprimen a la banda
normal (~250) y la asociación desaparece — verificado en el notebook.

### 8.2 Nivel transacción (n = 9.310)

| Variable | Tipo | fraud | decoy | normal | Uso |
|---|---|---:|---:|---:|---|
| `amount` | continua | 7.514–12.442 | 7.525–12.401 | 10–500 | única numérica comparable; trivial injected-vs-normal |
| `timestamp` | constante/clase | 12:00 | 13:00 | 10:00 | **circular — excluir** |
| `description` | categórica disjunta | 8 valores | 8 valores | 10 valores | **circular — excluir** |
| `embedding` | 768 floats | ruido | ruido | ruido | provider `fake`; sin señal |

### 8.3 Nivel patrón / ciclo

| Variable | n | Descripción |
|---|---:|---|
| `depth` | 30 | aristas por ciclo; 3–12, media 6,3, sd 3,25 |
| `amount` medio por patrón | 30 | agregable posicionalmente; homogeneidad intra-patrón ya analizada en J1 (v2) |
| tamaño de ciclo decoy | 15 | inferido; 3–12 |

---

## 9. Matriz preliminar de selección de pruebas

*(No se ejecutaron pruebas; evaluación de supuestos solamente.)*

| Comparación | Variable | Tipo | Unidad | Dependencia | Prueba candidata | Justificación | Limitaciones |
|---|---|---|---|---|---|---|---|
| Cuentas fraud vs no-fraud | `balance` | continua acotada | cuenta | débil (diádica) | Welch's t o Mann-Whitney | simétrica ~uniforme, n grande; se espera H0 (control negativo) | 8 cuentas multi-patrón → sensibilidad excluyéndolas |
| Cuentas fraud vs no-fraud | `risk_score` | continua [0,1] | cuenta | débil | Welch's t o Mann-Whitney | ídem; control negativo | ídem |
| Cuentas fraud vs resto (4 segmentos) | `n_tx_total`, `n_cp_*` | conteo discreto | cuenta | débil + circularidad si incluye fraud | Kruskal-Wallis / MWU por segmento | no paramétrico robusto a discreción | excluir o depurar fuente fraud para evitar circularidad |
| Cuentas, montos de actividad | `amount_mean_nofraud`, `amount_median_nofraud` | continua sesgada | cuenta | débil | Mann-Whitney / KW | métrica depurada de circularidad | reconstrucción pendiente (definir en NB de la etapa) |
| Tx fraud vs normal | `amount` | continua | tx | **fuerte** (30 clusters) | MWU **con remuestreo por patrón** o comparación de medianas por patrón | bandas disjuntas → resultado trivial | AUC≈1 mecánico; poco valor inferencial |
| Tx fraud vs decoy | `amount` | continua | tx | **fuerte** (30 vs 15 clusters) | MWU agrupado por patrón / equivalencia a nivel ciclo | contraste informativo real | requeriría agregación o método cluster-aware; scipy no instalado |
| Tx fraud vs decoy vs normal | `description`, `timestamp` | categórica | tx | — | χ² / Fisher | V=1 → χ² significativo trivial | **circular: no usar como evidencia** |
| Nivel patrón | `depth`, `amount` medio | conteo/continua | patrón | baja (8 cuentas compartidas) | descriptivo; KW si k grupos | n=30 pequeño | potencia limitada; solapamiento de cuentas |
| Segmento cuenta × clase | tabla 4×? | categórica | cuenta | — | χ² / Fisher | conteos grandes | `segment` deriva de los flags → V=1 circular |

**Pruebas descartadas de entrada:** cualquier prueba que asuma
independencia a nivel transacción sin corrección por cluster; cualquier
prueba sobre `timestamp`, `description`, `source_type` o agregados de
`amount` que incluyan la fuente fraud (circularidad); pruebas sobre
`embedding` (ruido del provider `fake`).

**Necesidad identificada (no implementar aún):** métodos que contemplen
agrupamiento — p. ej. permutación/remuestreo por `pattern_id` (bootstrap
por cluster), agregación a nivel ciclo (n=30/15), o U de Mann-Whitney
sobre medias por patrón. Si se requiere formalmente: modelos con efectos
de cluster (GEE / mixed models) o pruebas de rangos agrupadas — decidir en
la siguiente etapa.

---

## 10. Limitaciones metodológicas

1. **Independencia violada** a nivel transacción (clusters de 30 y 15
   ciclos) y débilmente a nivel cuenta (cuentas compartidas, aristas
   diádicas). Los p-valores pooled son optimistas.
2. **Circularidad estructural**: `timestamp`, `description`, `segment` y
   agregados de `amount`/`n_tx` que incluyen la fuente fraud reconstruyen
   la etiqueta. Mitigación: recalcular métricas excluyendo `source_type
   == 'fraud'` (implementado en el notebook como `*_nofraud`).
3. **Separación trivial** injected-vs-normal en `amount`, `timestamp` y
   `description` (propiedad del generador, `hardness=medium` solo
tampoco lo evita del todo: jitter ±25% y decoys homogeneizan fraud≈decoy).
4. **Sin scipy/statsmodels**: p-valores requerirán implementación manual
   (precedente: Jornada 1 implementó MWU, χ², KW, bootstrap y Cramér's V
   en numpy puro) o instalación autorizada.
5. **n pequeño a nivel patrón** (30 casos, 15 decoys): potencia limitada;
   las 8 cuentas compartidas rompen la independencia entre patrones.
6. **Decoy sin casos declarados**: la segmentación en 15 ciclos es
   **inferida** (aristas de cierre + rangos consecutivos), no una etiqueta
   del generador; documentar como supuesto.
7. **Datos sintéticos**: todo resultado describe el generador; no es
   evidencia sobre fraude real ni base para inferencia causal.
8. **`embedding`**: 768 floats aleatorios (`provider='fake'`) — sin
   información; excluido de la capa procesada.
9. **Sin dimensión temporal real**: un solo timestamp por fuente → no hay
   split temporal ni análisis deseries.

---

## 11. Recomendaciones para la siguiente etapa

1. **Implementar las pruebas en el notebook** `02_statistical_inference_
   data_audit.ipynb` → nuevo notebook de pruebas, manteniendo este como
   auditoría.
2. **Priorizar comparaciones nivel cuenta** (H-cuenta, H-actividad,
   H-monto-cuenta) donde la unidad es más próxima a independiente; usar
   `balance`/`risk_score` como controles negativos declarados.
3. **Depurar métricas de actividad**: versionar `*_nofraud` (excluir
   `source_type=='fraud'`) como variables candidatas limpias; valorar
   también `*_normal_only` (excluir fraud+decoy).
4. **Sensibilidad obligatoria**: repetir sin las 8 cuentas multi-patrón
   (`acc_177, acc_112, acc_886, acc_268, acc_755, acc_347, acc_763,
   acc_757`) y reportar Δ.
5. **Para nivel transacción**: si se ejecuta fraud-vs-decoy, agregar por
   patrón/ciclo (media de `amount` por ciclo → n=30 vs 15) o usar
   remuestreo por cluster; documentar que el resultado trivial
   injected-vs-normal no es informativo.
6. **Resolver scipy/statsmodels**: o bien implementar en numpy puro
   (precedente J1) o pedir autorización para `pip install scipy
   statsmodels` — no instalar sin permiso.
7. **Documentar la inferencia de ciclos decoy** como supuesto verificable
   (15 ciclos, profundidad 3–12, coincide con `decoy_ratio=0.5`).

---

## 12. Archivos

- `notebooks/02_diagnostic/02_statistical_inference_data_audit.ipynb`
  (nuevo; 20 celdas, **ejecutado sin errores**, solo inspección — sin
  pruebas de hipótesis)
- `reports/week_04/day_02_statistical_inference_data_audit.md` (este
  archivo)

## 13. Verificaciones de no-modificación

- `git status` al inicio y al final: solo archivos nuevos (notebook +
  reporte); **ningún dataset, pipeline, test ni notebook previo
  modificado**.
- Ninguna dependencia instalada ni actualizada.
- Ninguna prueba estadística ejecutada (solo descriptivos y verificaciones
  estructurales).
- No se realizaron commits ni cambios en la historia Git.
