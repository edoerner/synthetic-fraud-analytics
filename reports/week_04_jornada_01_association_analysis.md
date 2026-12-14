# Week 4 — Jornada 1: Análisis de Asociaciones (Correlation & Association)

**Proyecto:** 2026 Data Science Starter Kit — Fraud Analytics
**Notebook:** `notebooks/02_diagnostic/01_correlation_association.ipynb`
**Dataset:** `generated_v2` (`hardness=medium`), capa `data/processed/`
**Commit base:** `3cfbda9` (rama `main`, working tree limpio al inicio)

> **Dataset note.** This report documents the Jornada 1 run on
> `generated_v2`. The **canonical** dataset is now `generated_v3` —
> the E5 combination (`hardness=medium`, `num_fraud_rings=30`,
> `fraud_ring_depth_range=(3,12)`): 9,310 transactions
> (9,000 normal / 189 fraud / 121 decoy), 30 fraud cases. The
> notebook was re-executed on v3; see its §8 synthesis for the
> updated figures. See `reports/generated_v3_e5_combo_generation.json`.

---

## 1. Objetivo y unidades de análisis

Estudiar asociaciones estadísticas entre características de cuenta,
métricas de actividad transaccional y participación en fraude/decoy/patrones.

| Nivel | n | Unidad |
|---|---:|---|
| Cuenta | 1.000 | `account_id` |
| Transacción | 9.082 | `tx_id` |

Las unidades no se mezclan: toda asociación con etiquetas se calculó
dentro de una sola unidad.

## 2. Construcción de datos

- Carga vía `pd.read_parquet` sobre `data/processed/` con el patrón
  `find_project_root()` de los notebooks de Semana 3.
- Métricas de actividad **idénticas** a `03_account_activity_profile` y
  `04_account_segment_comparison` (mismo código de agregación, una fila por
  cuenta, `reindex` sobre `accounts`).
- Participación en patrones parseada de `fraud_cases.involved_accounts`
  (separador `|`): `n_patterns` por cuenta; `acc_997` → {pat_0, pat_2} y
  `acc_700` → {pat_1, pat_4} aparecen en 2 patrones.
- Verificado: conjunto de cuentas de `fraud_cases` (56) == endpoints de tx
  fraude (56); `n_patterns` suma 58 membresías (= Σ depth = 58 aristas).
- `account_df`: 1.000 × 25 (5 cuentas + 17 métricas + flags + `n_patterns`
  + `log10_amount_total` + `segment`). Segmentos: normal_only 921,
  fraud_only 55, decoy_only 23, fraud_and_decoy 1 (`acc_301`).

## 3. Métodos estadísticos implementados

`scipy`/`statsmodels` no están en el entorno y no se instalaron dependencias.
Se implementaron en numpy puro:

- **Pearson r** y **Spearman ρ** (`pandas.corr`).
- **p-valores por permutación** (B = 5.000, permutaciones compartidas entre
  pares, test bilateral).
- **IC95 bootstrap percentil** (B = 2.000) para 15 asociaciones clave.
- **Punto-biserial** (= Pearson con indicador binario) + **U de
  Mann-Whitney** con corrección por empates y aproximación normal
  (p vía `math.erfc`).
- **Cramér's V** con χ² y p-valor vía **gamma incompleta superior**
  `Q(a,x)` implementada (fracción continua + serie, Numerical Recipes).
- **Kruskal-Wallis** H con corrección por empates, gl = k−1, p vía χ².

## 4. Resultados cuantitativos principales

### 4.1 Nivel cuenta — asociaciones con etiquetas

| Par | Pearson r | Spearman ρ | IC95 boot | ¿Excluye 0? |
|---|---:|---:|---|---|
| risk_score × fraud_involved | 0.059 | 0.059 | [−0.004, 0.119] | No |
| balance × fraud_involved | 0.038 | 0.038 | [−0.025, 0.105] | No |
| n_tx_sent × fraud_involved | 0.077 | 0.073 | [0.014, 0.136] | Sí (débil) |
| n_tx_received × fraud_involved | 0.066 | 0.058 | [−0.007, 0.134] | No |
| amount_mean × fraud_involved | 0.809 | 0.389 | [0.743, 0.864] | Sí (mecánica) |
| amount_median × fraud_involved | 0.087 | 0.093 | [0.024, 0.145] | Sí (débil) |
| n_unique_counterparties_total × fraud | 0.101 | — | [0.039, 0.168] | Sí (débil) |
| share_top_counterparty_out × fraud | −0.065 | — | [−0.111, −0.015] | Sí (débil, negativo) |
| net_transaction_amount × fraud | 0.013 | −0.003 | [−0.083, 0.112] | No |
| risk_score × decoy_involved | −0.034 | −0.035 | [−0.093, 0.027] | No |

- `risk_score` y `balance`: **controles negativos limpios** (IC incluyen 0).
- `amount_mean × fraud_involved`: r=0.81 pero ρ=0.39 — divergencia por
  distribución bimodal; la asociación es **mecánica** (las tx de fraude
  inyectan montos ~10⁴ en el promedio de la cuenta → circular con el label).
- Volumen/conectividad: asociaciones reales pero **débiles** (|r| ≤ 0.10).

### 4.2 Kruskal-Wallis por segmento (nivel cuenta)

| Métrica | H | gl | p |
|---|---:|---:|---:|
| amount_mean | 218.1 | 3 | ≈0 (trivial/mecánica) |
| n_unique_counterparties_total | 15.2 | 3 | 0.002 |
| n_tx_sent | 8.0 | 3 | 0.046 |
| balance | 5.0 | 3 | 0.168 |
| risk_score | 5.4 | 3 | 0.144 |
| share_top_counterparty_out | 7.4 | 3 | 0.060 |

### 4.3 Nivel transacción — `amount` vs clase

| Contraste | n+ / n− | Punto-biserial | AUC (Mann-Whitney) | p |
|---|---:|---:|---:|---:|
| fraud vs normal+decoy | 58 / 9.024 | 0.818 | 0.9986 | ≈0 |
| decoy vs normal+fraud | 24 / 9.058 | 0.535 | 0.9970 | ≈0 |
| **fraud vs normal_only** | 58 / 9.000 | 0.974 | **1.0000** | ≈0 |
| **decoy vs normal_only** | 24 / 9.000 | 0.955 | **1.0000** | ≈0 |
| fraud vs decoy | 58 / 24 | — | 0.4641 | 0.614 |

Bandas de `amount`: normal [10.07, 499.95]; fraud [7.502, 12.412];
decoy [7.574, 12.498]. Separación **perfecta** inyectadas vs normal;
fraud y decoy **indistinguibles** entre sí por monto.

### 4.4 Colinealidad con la clase (leakage estructural)

- `timestamp × source_type`: **Cramér's V = 1.000** (χ²=18.164, gl=4).
  10:00→normal (9.000), 12:00→fraud (58), 13:00→decoy (24).
- `description × source_type`: **Cramér's V = 1.000** (χ²=18.164, gl=48).
  Las 25 descripciones son exclusivas de una sola clase: 11 solo-normal,
  9 solo-fraude, 5 solo-decoy.
- `segment × fraud_involved` / `× decoy_involved`: V = 1.000 — **trivial
  por construcción** (el segmento se define con esos flags).

### 4.5 Dependencia intra-patrón

- 58 tx fraude → 10 patrones (1 tx por arista, 0 sin asignar).
- Std de `amount` intra-patrón = 97.7% del pooled → los montos NO están
  agrupados homogéneamente por patrón; todos comparten la banda
  ~[7.5k, 12.5k] (medias por patrón 9.2k–11.2k).
- **Sensibilidad** excluyendo `acc_997` y `acc_700`: |Δr| ≤ 0.011 en todos
  los pares clave → resultados robustos.

## 5. Hipótesis diagnósticas (para jornadas posteriores)

- **H1 — Actividad diferencial:** cuentas en patrones tienen mayor volumen
  transaccional. *Parcialmente consistente*: |r| ≤ 0.10, significativo pero
  débil; el efecto es pequeño en magnitud.
- **H2 — `risk_score` como control negativo:** *consistente* — IC incluyen
  0; el generador no inyectó señal en `risk_score`.
- **H3 — Montos homogéneos intra-patrón:** *no confirmada* — dispersión
  intra-patrón ≈ pooled (97.7%); la dependencia es estructural (ciclos),
  no de monto.
- **H4 — Decoy como clase intermedia:** *no confirmada en monto* — decoy
  comparte banda con fraude y es indistinguible por `amount` (AUC=0.46);
  pendiente comparar en métricas de red/actividad.
- **H5 — Concentración de contrapartes en fraude:** *no confirmada* —
  `share_top_counterparty_out` es débilmente NEGATIVO con fraude.

## 6. Limitaciones y riesgos

1. **Leakage estructural:** `timestamp`, `description` y `amount` permiten
   reconstruir la clase con V=1 / AUC=1. Son propiedades del generador.
2. **Dependencia intra-patrón:** 58 eventos fraude = 10 ciclos; tamaño
   efectivo ~10. Los p-valores pooled son optimistas.
3. **Asociaciones triviales:** `segment` deriva de los flags → V=1
   circular; documentado, no interpretado.
4. **`amount_*` por cuenta es circular:** hereda las tx de fraude del
   propio label.
5. **Sin scipy:** p-valores por permutación/bootstrap (B finitos);
   γ incompleta y χ²/Kruskal-Wallis implementados a mano (verificados
   contra casos conocidos: p≈0 en χ² grandes, V=1 en tablas diagonales).
6. **Datos sintéticos:** resultados describen el generador; sin
   generalización a datos reales. Sin inferencia causal.
7. **Pearson vs Spearman divergentes** en variables con colas pesadas
   (`amount_mean`): se reportan ambos.

## 7. Validaciones ejecutadas

- Notebook ejecutado de principio a fin con `nbconvert --execute`: **0 errores**.
- 13/13 checks de insumos pasaron (dimensiones, unicidad, FK, sin nulos,
  presencia de `decoy` ⇒ generated_v2, 3 timestamps).
- `account_df`: 1.000 filas, 4 segmentos exhaustivos sin UNCLASSIFIED.
- `n_patterns` suma 58 = Σ `fraud_cases.depth` = Σ largo de
  `involved_accounts`; cuentas de patrones == endpoints tx fraude.
- Sensibilidad sin cuentas compartidas: |Δr| ≤ 0.011.
- Resultados reproducibles: `RNG` con semilla fija (20261214).
- `git status`: solo archivos nuevos (notebook + este reporte); sin
  modificaciones a notebooks de Semana 3 ni a datos.

## 8. Archivos

- `notebooks/02_diagnostic/01_correlation_association.ipynb` (nuevo, 26 celdas, ejecutado)
- `reports/week_04_jornada_01_association_analysis.md` (este archivo)

## 9. Problemas pendientes

- La construcción de métricas de actividad está **duplicada** en NB03,
  NB04 y este notebook (~80 líneas ×3). Candidato a extraer a
  `src/features/` en una jornada futura (requiere decisión del usuario).
- `data/features/` sigue vacía: las métricas no se persisten (por
  restricción de la jornada).
- Para H1/H4 haría falta análisis a nivel **arista/red** (grafo de
  contrapartes), fuera del alcance de esta jornada.
