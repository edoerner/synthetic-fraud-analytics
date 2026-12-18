# Semana 4 — Jornada 3: Experimentación y fundamentos de causalidad

**Proyecto:** Synthetic Financial Fraud Analytics
**Notebook:** `notebooks/02_diagnostic/03_experimental_causal_analysis.ipynb`
**Fecha:** 2026-12-18

> **Advertencia metodológica.** Este ejercicio es una **simulación completamente sintética** de un experimento aleatorizado (RCT). El efecto causal es introducido artificialmente en el mecanismo de generación de resultados potenciales. **No constituye evidencia** sobre fraude real ni sobre la efectividad de políticas reales, y no debe confundirse con los análisis sobre los datos históricos del proyecto.

---

## 1. Diseño experimental

Se simuló un RCT para evaluar el impacto de una nueva política de priorización de alertas de fraude.

| Elemento | Especificación |
|---|---|
| Unidad de aleatorización | Clúster operativo |
| Clústeres | 40 (20 tratamiento / 20 control) |
| Casos por clúster | 50 |
| Casos totales | 2.000 |
| Resultado (Y) | Fraude detectado dentro de 24 h (binaria) |
| Tratamiento | Nueva política de priorización de alertas |
| Control | Política habitual |
| Semilla | `20261218` (reproducibilidad) |
| Tasa esperada en control | ≈ 60% |
| Efecto esperado | ≈ +10 puntos porcentuales |

### Mecanismo de resultados potenciales

- Cada clúster tiene una propensión basal de detección `p0_c ~ N(0.60, 0.05)` truncada a [0.40, 0.80], lo que introduce **heterogeneidad entre clústeres**.
- El efecto del tratamiento por clúster es `tau_c ~ N(0.10, 0.02)` truncado a [0.04, 0.16].
- La probabilidad de detección de cada caso combina la propensión del clúster con un efecto leve de las covariables (`alert_risk_score`, `alert_complexity`).
- Se generan los resultados potenciales `y0` e `y1` por caso; solo se observa el correspondiente al brazo asignado (consistencia).
- Supuestos: *SUTVA* simplificado (sin interferencia), asignación independiente de las características y ausencia de *attrition*.

## 2. Verificación de la aleatorización

La asignación se realizó permutando los 40 clústeres con la semilla fija. Resultado: **20 clústeres / 1.000 casos por brazo**, 50 casos por clúster en ambos grupos.

Balance inicial a **nivel clúster** (unidad de aleatorización), diferencias estandarizadas de medias (SMD):

| Covariable | Media trat. | Media control | SMD | \|SMD\| |
|---|---|---|---|---|
| `alert_risk_score` | 0.5005 | 0.4939 | 0.193 | **0.193** |
| `alert_complexity` | 0.5057 | 0.5029 | 0.082 | 0.082 |
| `sev_high` | 0.1900 | 0.1880 | 0.034 | 0.034 |
| `sev_low` | 0.4130 | 0.4060 | 0.086 | 0.086 |
| `sev_medium` | 0.3970 | 0.4060 | −0.130 | 0.130 |

A nivel caso el balance es aún mejor (máx. \|SMD\| ≈ 0.025), pero **no es la unidad relevante**: al aleatorizar clústeres, lo que importa es el balance de las medias por clúster. Con solo 20 clústeres por brazo, una covariable (`alert_risk_score`) supera ligeramente el umbral convencional de 0.1. Esto es esperado en RCTs por clústeres pequeños y se documenta como limitación menor; no invalida el diseño porque la asignación es aleatoria y la inferencia se hace a nivel clúster.

## 3. Resultados

| Brazo | Casos | Detectados <24 h | Tasa |
|---|---|---|---|
| Control | 1.000 | 616 | 0.616 |
| Tratamiento | 1.000 | 680 | 0.680 |
| **Diferencia** | | | **+0.064** |

## 4. Estimación del ATE

ATE estimado como diferencia de medias de las tasas de detección por clúster:

- **ATE estimado:** +0.0640
- **ATE verdadero (media de `tau_c` en los 40 clústeres):** +0.1021
- **Error de estimación:** −0.0381
- Tasas potenciales medias: `p1` = 0.7036, `p0` = 0.6015

El estimador no recupera el parámetro con exactitud: con 40 clústeres el error de muestreo es sustancial. Esto ilustra un punto central de la inferencia en experimentos por clústeres: **el número efectivo de observaciones es 40, no 2.000**.

## 5. Inferencia (unidad de aleatorización = clúster)

Prueba t de Welch sobre las 40 tasas de clúster (20 vs 20), α = 0.05:

| Métrica | Valor |
|---|---|
| Diferencia de medias | +0.0640 |
| Error estándar (Welch) | 0.0300 |
| gl (Welch) | ≈ 37.0 |
| **IC 95%** | **[+0.0032, +0.1248]** |
| t de Welch | 2.133 |
| p-valor bilateral | 0.0396 |
| ¿Significativo al 5%? | **Sí** |
| ¿Contiene el ATE verdadero (0.1021)? | **Sí** |

### Contraste con el análisis ingenuo a nivel caso

| Métrica | Nivel caso (incorrecto) | Nivel clúster (correcto) |
|---|---|---|
| Diferencia | +0.0640 | +0.0640 |
| p-valor | 0.0027 | 0.0396 |

El análisis ingenuo trata los 2.000 casos como independientes. El ICC(1) intra-clúster estimado por ANOVA es ≈ 0.023 con efecto de diseño ≈ 2.2: suficiente para que el p-valor ingenuo sea notablemente más pequeño (0.003 vs 0.040). La unidad efectiva de inferencia es el clúster.

## 6. Interpretación

- **Significancia:** el efecto es estadísticamente significativo al 5% dentro de esta simulación.
- **Magnitud:** +6.4 p.p. estimados frente a +10.2 p.p. verdaderos; el IC 95% es amplio ([+0.3, +12.5] p.p.) y contiene el valor real.
- **Relevancia práctica:** ilustra cómo se comunicaría magnitud + incertidumbre; en un escenario real una mejora de ~6–12 p.p. en detección <24 h sería relevante, pero aquí solo es pedagógico.
- **Efecto verdadero vs. estimado:** la brecha (−3.8 p.p.) es error de muestreo puro — la aleatorización es perfecta por construcción.

## 7. Validaciones ejecutadas

- Notebook ejecutado completo sin errores (`nbclient`, kernel `python3` del `.venv`).
- Exactamente 40 clústeres y asignación balanceada 20/20 con 50 casos por clúster.
- Reproducibilidad: misma semilla → mismos parámetros de clúster (verificado por aserción).
- **Independencia del dataset histórico:** el experimento no comparte columnas ni identificadores con `accounts.parquet`, `fraud_cases.parquet` ni `transactions.parquet`; todos los datos se generan desde `np.random.default_rng(20261218)`. El análisis nunca lee `data/raw` ni `data/processed`.
- Inferencia realizada a nivel clúster (n = 40), no a nivel caso.

## 8. Limitaciones y amenazas a la validez causal

1. **Datos completamente simulados.** El resultado es generado por un mecanismo paramétrico artificial.
2. **Efecto causal introducido artificialmente.** El "+10 p.p." es un parámetro del simulador, no un hallazgo.
3. **Sin evidencia sobre fraude real.** Ninguna conclusión aplica a los datos históricos ni a producción.
4. **Condiciones controladas.** Se supone SUTVA, asignación perfecta y ausencia de *attrition*.
5. **Interferencia en producción.** En despliegues reales puede haber spillovers entre unidades (recursos compartidos, comunicación entre equipos), violando SUTVA.
6. **Validez externa limitada.** Solo 40 clústeres sintéticos homogéneos (50 casos fijos); la selección de clústeres y el contexto temporal restringen la generalización.
7. **Restricciones operativas.** Duración del experimento, capacidad de los equipos y efectos de aprendizaje no modelados.

**Validez interna vs. externa:** la validez *interna* es alta por diseño (aleatorización, balance verificado, inferencia a la unidad correcta). La validez *externa* es baja por construcción: es una demostración metodológica, no una estimación transportable.

## 9. Decisiones metodológicas y pendientes

- Se optó por **asignación aleatoria simple de clústeres** (no estratificada) para reflejar el escenario más común; el leve desbalance en `alert_risk_score` (SMD ≈ 0.19) se documenta en lugar de corregirse, ya que la aleatorización —no el balance ex post— es lo que garantiza la validez causal.
- La inferencia usa **t de Welch** por robustez ante varianzas desiguales entre brazos.
- El ICC se estimó con ANOVA de un factor clásico sobre el resultado binario a nivel caso.
- Pendiente (fuera de alcance): réplica del experimento con múltiples semillas para evaluar la tasa de cobertura empírica del IC 95%.

## 10. Estado Git

- Rama: `main`. Sin commits ni push (según lo solicitado).
- Archivos creados:
  - `notebooks/02_diagnostic/03_experimental_causal_analysis.ipynb`
  - `reports/week_04_jornada_03_causal_experimentation.md`
- No se modificaron notebooks ni reportes de jornadas anteriores.
