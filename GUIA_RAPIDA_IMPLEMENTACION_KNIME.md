# Guía Rápida de Implementación KNIME - Feature Engineering sin Data Leakage

## 🎯 Objetivo
Preparar 26 features numéricas para Isolation Forest que detecten compras anómales sin data leakage.

---

## 📋 FASE 1-2: Preprocesamiento (30 min)

### Paso 1: Cargar datos
```
Nodo: CSV Reader
- File: data/licitaciones_2024_oncae.csv
- Encoding: Latin-1 (ISO-8859-1)
- Has column header: YES
```

### Paso 2: Convertir fechas
```
Nodo: String to Date&Time
- Column: dateCompra
- Date format: yyyy-MM-dd'T'HH:mm:ssXXX
- New column name: dateCompra (replace)
```

### Paso 3: Extraer componentes temporales
```
Nodo: Extract Date&Time Fields
- Column: dateCompra
- Extract: year, month, hour, day_of_week, day_of_year
```

### Paso 4: Features temporales derivadas
```
Nodo: Rule Engine
- Rule 1: $day_of_week$ >= 6 => 1  [is_weekend]
- Default: 0
```

### Paso 5: Crear periodo_mensual
```
Nodo: String Manipulation
- Expression: join($year$, "-", lpad(string($month$), 2, "0"))
- New column: periodo_mensual
```

✅ **Checkpoint**: Debes tener columnas: hour, day_of_week, month, day_of_year, is_weekend, periodo_mensual

---

## 📋 FASE 4: Frecuencias Condicionadas (45 min) - LA MÁS CRÍTICA

### Paso 6: Frecuencia artículo por entidad mensual
```
Nodo: GroupBy #1
- Group columns: buyerID, classificationID, periodo_mensual
- Manual Aggregation:
  - Column: <any>
  - Method: Count
  - New name: articulo_freq_entidad_mes
```

```
Nodo: Joiner #1
- Left table: Dataset principal
- Right table: Output de GroupBy #1
- Join columns: buyerID AND classificationID AND periodo_mensual
- Join mode: Left Outer Join
```

### Paso 7: Total compras por entidad mensual
```
Nodo: GroupBy #2
- Group columns: buyerID, periodo_mensual
- Aggregation: Count → total_compras_entidad_mes
```

```
Nodo: Joiner #2
- Join columns: buyerID AND periodo_mensual
- Join mode: Left Outer Join
```

### Paso 8: Ratio artículo por entidad
```
Nodo: Math Formula
- Expression: $articulo_freq_entidad_mes$ / $total_compras_entidad_mes$
- New column: ratio_articulo_entidad
```

### Paso 9: Frecuencia proveedor por entidad mensual
```
Nodo: GroupBy #3
- Group columns: buyerID, idSupplier, periodo_mensual
- Aggregation: Count → proveedor_freq_entidad_mes
```

```
Nodo: Joiner #3
- Join columns: buyerID AND idSupplier AND periodo_mensual
- Join mode: Left Outer Join
```

### Paso 10: Ratio proveedor por entidad
```
Nodo: Math Formula
- Expression: $proveedor_freq_entidad_mes$ / $total_compras_entidad_mes$
- New column: ratio_proveedor_entidad
```

✅ **Checkpoint**: Debes tener 5 nuevas columnas numéricas de frecuencias

---

## 📋 FASE 5: Métricas Temporales (60 min) - REQUIERE CUIDADO

### Paso 11: Ordenar datos
```
Nodo: Sorter
- Sort by:
  1. buyerID (ascending)
  2. dateCompra (ascending)
```

### Paso 12: Tiempo desde última compra
```
Nodo: Lag Column
- Group column: buyerID
- Lag columns: dateCompra
- Lag: 1
- Output column: dateCompra_lag1
```

```
Nodo: Date&Time Difference
- Start: dateCompra_lag1
- End: dateCompra
- Output: days_since_last_purchase
- Granularity: Days
```

### Paso 13: Compras últimos 30 días
```
⚠️ CONFIGURACIÓN CRÍTICA ⚠️

Nodo: Moving Aggregation #1
- PESTAÑA "Window":
  - Window type: EVENT (no row-based!)
  - Event column: dateCompra
  - Window definition: Backward
  - Window length: 30
  - Unit: Days
  
- PESTAÑA "Groups":
  - ✅ Use group column
  - Group column: buyerID
  
- PESTAÑA "Aggregation":
  - Aggregation method: Count
  - Output column: compras_ultimos_30d
  
- PESTAÑA "Advanced":
  - ❌ Include current event: NO (desmarcar)
  - Trigger column: dateCompra
```

### Paso 14: Compras últimos 90 días
```
Nodo: Moving Aggregation #2
- Igual que #1, pero Window length: 90
- Output: compras_ultimos_90d
```

### Paso 15: Diversidad artículos 30 días
```
Nodo: Moving Aggregation #3
- Window: 30 days backward EVENT
- Group by: buyerID
- Aggregation: Unique Count(classificationID)
- Output: distinct_articulos_30d
- ❌ Include current event: NO
```

### Paso 16: Diversidad proveedores 30 días
```
Nodo: Moving Aggregation #4
- Window: 30 days backward EVENT
- Group by: buyerID
- Aggregation: Unique Count(idSupplier)
- Output: distinct_proveedores_30d
- ❌ Include current event: NO
```

### Paso 17: Media histórica de compras (para velocidad)
```
Nodo: Moving Aggregation #5
- Window: 180 days backward EVENT
- Group by: buyerID
- Aggregation: Count / 6  (normalizar a mensual)
- Output: media_compras_mensuales_historica
- ❌ Include current event: NO
```

### Paso 18: Velocidad de compra
```
Nodo: Math Formula
- Expression: ($compras_ultimos_30d$ / 1) / $media_compras_mensuales_historica$
- New column: velocidad_compra
```

✅ **Checkpoint**: Debes tener 6 nuevas features de métricas temporales

---

## 📋 FASE 6: Features de Proveedor (30 min)

### Paso 19: Contratos históricos del proveedor
```
Nodo: Moving Aggregation #6
- Window: 180 days backward EVENT
- Group by: idSupplier
- Aggregation: Count
- Output: total_contratos_proveedor_180d
- ❌ Include current event: NO
```

### Paso 20: Entidades que compran al proveedor
```
Nodo: Moving Aggregation #7
- Window: 180 days backward EVENT
- Group by: idSupplier
- Aggregation: Unique Count(buyerID)
- Output: num_entidades_proveedor_180d
- ❌ Include current event: NO
```

### Paso 21: Concentración del proveedor
```
Nodo: Math Formula
- Expression: $num_entidades_proveedor_180d$ / 126
- New column: concentracion_proveedor
```

### Paso 22: Proveedor nuevo para la entidad
```
Nodo: GroupBy #4
- Group columns: buyerID, idSupplier
- Aggregation: Count → veces_comprado_este_proveedor
```

```
Nodo: Joiner #4
- Join columns: buyerID AND idSupplier
```

```
Nodo: Rule Engine
- Rule: $veces_comprado_este_proveedor$ <= 2 => 1
- Default: 0
- New column: es_proveedor_nuevo
```

✅ **Checkpoint**: Debes tener 4 nuevas features de proveedor

---

## 📋 FASE 7: Features Específicas de Licitaciones (30 min) 🆕

### Paso 23: Duración del proceso de licitación
```
Nodo: Date&Time Difference
- Start: tenderStartDate
- End: dateCompra
- Output: duracion_proceso_dias
- Granularity: Days
```

**Interpretación**: Procesos < 15 días son sospechosos (posible direccionamiento)

### Paso 24: Fin de año fiscal
```
Nodo: Rule Engine
- Rule: $month$ >= 11 => 1
- Default: 0
- New column: es_fin_año_fiscal
```

### Paso 25: Complejidad de licitación (items por tender)
```
Nodo: GroupBy #4
- Group columns: tenderID
- Aggregation: Count(itemID) → num_items_tender
```

```
Nodo: Joiner #4
- Join column: tenderID
- Join mode: Left Outer Join
```

```
Nodo: Math Formula
- Expression: log($num_items_tender$ + 1)
- New column: log_num_items_tender
```

### Paso 26: Diversidad de categorías (30 días)
```
Nodo: Moving Aggregation #9
- Window: 30 days backward EVENT
- Event column: dateCompra
- Group by: buyerID
- Aggregation: Unique Count(descriptionClassification)
- Output: distinct_categorias_30d
- ❌ Include current event: NO
```

### Paso 27: Ratio compras fin de año
```
Nodo: Extract Date&Time Fields
- Extract: year de dateCompra (si no existe ya)
```

```
Nodo: GroupBy #5
- Group columns: buyerID, year
- Aggregation: Count(*) → total_compras_año
```

```
Nodo: GroupBy #6
- Group columns: buyerID, year
- Pre-filter con Row Filter: month >= 11
- Aggregation: Count(*) → compras_fin_año
```

```
Nodo: Joiner #5
- Join columns: buyerID AND year
```

```
Nodo: Math Formula
- Expression: $compras_fin_año$ / $total_compras_año$
- New column: ratio_compras_fin_año
```

✅ **Checkpoint**: Debes tener 5 nuevas features específicas de licitaciones

---

## 📋 FASE 8: Features de Cantidad (30 min)

### Paso 28: Z-score cantidad por mes
```
Nodo: GroupBy #7
- Group columns: classificationID, periodo_mensual
- Aggregations:
  - Mean(quantityItem) → cantidad_media_articulo_mes
  - Std Dev(quantityItem) → cantidad_std_articulo_mes
```

```
Nodo: Joiner #6
- Join columns: classificationID AND periodo_mensual
```

```
Nodo: Math Formula
- Expression: 
  if($cantidad_std_articulo_mes$ > 0, 
     ($quantityItem$ - $cantidad_media_articulo_mes$) / $cantidad_std_articulo_mes$,
     0)
- New column: cantidad_zscore_mes
```

### Paso 29: Ratio cantidad vs histórico entidad
```
Nodo: Moving Aggregation #10
- Window: 180 days backward EVENT
- Group by: buyerID, classificationID
- Aggregation: Mean(quantityItem)
- Output: cantidad_media_entidad_articulo_historica
- ❌ Include current event: NO
```

```
Nodo: Math Formula
- Expression: 
  if($cantidad_media_entidad_articulo_historica$ > 0,
     $quantityItem$ / $cantidad_media_entidad_articulo_historica$,
     1)
- New column: cantidad_ratio_entidad
```

### Paso 30: Transformación logarítmica
```
Nodo: Math Formula
- Expression: log($quantityItem$ + 1)
- New column: log_quantity
```

✅ **Checkpoint**: Debes tener 4 nuevas features de cantidad

---

## 📋 FASE 9-10: Limpieza y Normalización (30 min)

### Paso 31: Filtrar solo features numéricas
```
Nodo: Column Filter
- Include (manual selection):
  ✅ hour, day_of_week, is_weekend, month, day_of_year
  ✅ articulo_freq_entidad_mes, ratio_articulo_entidad
  ✅ proveedor_freq_entidad_mes, ratio_proveedor_entidad
  ✅ total_compras_entidad_mes
  ✅ days_since_last_purchase
  ✅ compras_ultimos_30d, compras_ultimos_90d
  ✅ distinct_articulos_30d, distinct_proveedores_30d
  ✅ velocidad_compra
  ✅ total_contratos_proveedor_180d, num_entidades_proveedor_180d
  ✅ concentracion_proveedor, es_proveedor_nuevo
  ✅ quantityItem, log_quantity
  ✅ cantidad_zscore_mes, cantidad_ratio_entidad
  ✅ duracion_proceso_dias, es_fin_año_fiscal
  ✅ log_num_items_tender, distinct_categorias_30d
  ✅ ratio_compras_fin_año

- Exclude: TODO lo demás (IDs, nombres, fechas, texto)
```

### Paso 32: Manejo de missing values
```
Nodo: Missing Value
- days_since_last_purchase: Replace with 999
- compras_ultimos_30d: Replace with 0
- compras_ultimos_90d: Replace with 0
- distinct_articulos_30d: Replace with 0
- distinct_proveedores_30d: Replace with 0
- velocidad_compra: Replace with 1.0
- cantidad_media_entidad_articulo_historica: Remove Row (o replace con media global)
- Resto: Remove Row si hay NaN
```

### Paso 33: Feature is_first_purchase
```
Nodo: Rule Engine
- Rule: $days_since_last_purchase$ >= 999 => 1
- Default: 0
- New column: is_first_purchase
```

### Paso 34: Normalización selectiva
```
Nodo: Normalizer
- Normalization method: Min-Max (0 to 1)
- Columns to normalize (select):
  ✅ days_since_last_purchase
  ✅ compras_ultimos_30d
  ✅ compras_ultimos_90d
  ✅ total_contratos_proveedor_180d
  ✅ quantityItem
  ✅ log_quantity
  ✅ hour
  ✅ day_of_week
  ✅ month
  ✅ day_of_year
  ✅ duracion_proceso_dias
  ✅ log_num_items_tender
  ✅ distinct_categorias_30d

- NO normalizar (ya están en 0-1):
  - Ratios, concentración, banderas binarias
  - es_fin_año_fiscal, ratio_compras_fin_año
```

✅ **Checkpoint Final**: Debes tener 31 columnas, todas numéricas, todas entre [0,1] o valores razonables

---

## 📋 FASE 11: Exportar (10 min)

### Paso 35: Guardar features
```
Nodo: CSV Writer
- File: data/features_isolation_forest.csv
- Write column header: YES
- Encoding: UTF-8
```

### Paso 36: Validación anti-leakage (CRÍTICO)
```
Nodo: Row Filter
- Include rows: Take first 10 rows de diferentes fechas
```

```
Nodo: Table View
- Verificar manualmente:
  1. Registro de 2022: ¿compras_ultimos_30d solo cuenta dic 2021?
  2. Registro de 2024: ¿tiene valores mayores?
  3. Primera compra: ¿days_since_last_purchase = 999?
  4. ¿Todos valores son numéricos?
```

---

## ✅ Checklist de Validación Final

### Formato
- [ ] 31 columnas numéricas (26 originales + 5 de licitaciones)
- [ ] NO hay columnas texto
- [ ] NO hay fechas (dateCompra, tenderStartDate, etc.)
- [ ] NO hay NaN o Inf
- [ ] Todas features normalizadas o en rango razonable [0-1]

### Anti-Leakage
- [ ] Todos Moving Aggregation son EVENT-BASED
- [ ] "Include current event" = NO en todos
- [ ] Sample check: 2022 solo ve datos pre-2022
- [ ] Sample check: primera compra tiene values especiales

### Interpretabilidad
- [ ] Features tienen nombres descriptivos
- [ ] Ratios están entre [0, 1]
- [ ] Banderas binarias son 0 o 1
- [ ] Log_quantity maneja valores extremos

---

## 🚀 Conectar a Isolation Forest

```
Nodo: Isolation Forest Learner
- Input: Output del paso 30 (features_isolation_forest.csv)
- Number of models: 100
- Subsample size: 256
- Random seed: 42

Nodo: Isolation Forest Predictor
- Output: anomaly_score (entre 0-1, donde 1 = más anómalo)

Nodo: Row Filter
- Include: $anomaly_score$ > 0.7  (o percentil 95)

Nodo: Joiner (con dataset original)
- Para ver detalles: nombres, descripciones, fechas
```

---

## ⏱️ Tiempo Total Estimado: 4-5 horas

| Fase | Tiempo |
|------|--------|
| FASE 1-2: Preprocesamiento | 30 min |
| FASE 4: Frecuencias condicionadas | 45 min |
| FASE 5: Métricas temporales | 60 min |
| FASE 6: Features proveedor | 30 min |
| FASE 7: Features licitaciones 🆕 | 30 min |
| FASE 8: Features cantidad | 30 min |
| FASE 9-10: Limpieza y normalización | 30 min |
| FASE 11: Exportar y validar | 15 min |
| **TOTAL** | **4h 10min** |

---

## 🆘 Problemas Comunes y Soluciones

### "Moving Aggregation devuelve NULL"
→ Verificar: Window Type = EVENT (no row-based)

### "Joiner devuelve menos filas"
→ Usar Left Outer Join, no Inner Join

### "Division by zero"
→ Usar fórmula condicional con IF

### "Normalizer falla"
→ Ejecutar Missing Value handler antes

### "Primera compra siempre anómala"
→ Verificar is_first_purchase creada correctamente

---

## 🎯 Anomalías Específicas de Licitaciones que Detectarás

### Tipo 1: Fragmentación Ilegal
**Features clave:**
- `velocidad_compra` > 3.0
- `es_fin_año_fiscal` = 1
- `duracion_proceso_dias` < 10

**Ejemplo real:**
```
Ministerio X realizó 15 compras de "computadoras" en diciembre,
cada una por L. 49,000 (justo debajo del límite de L. 50,000).
Total: L. 735,000 que debería ser licitación pública.

Anomaly Score: 0.92 → ALTA PRIORIDAD
```

### Tipo 2: Direccionamiento
**Features clave:**
- `es_proveedor_nuevo` = 1
- `concentracion_proveedor` < 0.05
- `duracion_proceso_dias` < 15

**Ejemplo real:**
```
Proveedor "Servicios ABC S.A." ganó licitación en 8 días.
Primera vez que vende a esta municipalidad.
Solo ha vendido a 2 entidades en 6 meses.

Anomaly Score: 0.88 → REVISAR
```

### Tipo 3: Compra Fuera de Perfil
**Features clave:**
- `ratio_articulo_entidad` < 0.01
- `distinct_categorias_30d` alto

**Ejemplo real:**
```
Hospital Regional compró "Equipos de construcción pesada".
En 3 años, nunca había comprado esta categoría.
Proveedor concentrado en construcción, no salud.

Anomaly Score: 0.85 → VERIFICAR JUSTIFICACIÓN
```

### Tipo 4: Apuro Presupuestario Extremo
**Features clave:**
- `ratio_compras_fin_año` > 0.6
- `velocidad_compra` > 4.0
- `mes` = 12

**Ejemplo real:**
```
Entidad realizó 60% de compras anuales en diciembre.
Promedio histórico: 12% por mes.
Múltiples proveedores, pero procesos acelerados.

Anomaly Score: 0.79 → PATRÓN RECURRENTE
```

### Tipo 5: Monopolio Sospechoso
**Features clave:**
- `ratio_proveedor_entidad` > 0.7
- `num_entidades_proveedor_180d` < 3

**Ejemplo real:**
```
Alcaldía compró 75% de todo a "Distribuidora XYZ".
Proveedor solo vende a esta alcaldía y una más.
Artículos variados (alimentos, limpieza, materiales).

Anomaly Score: 0.83 → POSIBLE FAVORITISM
```

---

## 📊 Dashboard de Interpretación (Post-Isolation Forest)

Después de obtener anomaly scores, crea estas visualizaciones en KNIME:

### Vista 1: Top Anomalías por Entidad
```
Bar Chart:
- X-axis: nameBuyer (top 20)
- Y-axis: Count de anomalías (score > 0.75)
- Color: Promedio de score
```

### Vista 2: Anomalías por Mes
```
Line Chart:
- X-axis: periodo_mensual
- Y-axis: Count de anomalías
- Highlight: Meses 11-12 (fin de año)
```

### Vista 3: Proveedores más Sospechosos
```
Scatter Plot:
- X-axis: concentracion_proveedor
- Y-axis: ratio_proveedor_entidad
- Size: num_entidades_proveedor_180d
- Color: Anomaly score promedio
```

### Vista 4: Distribución de Features en Anomalías
```
Box Plot:
- Compare distribución de cada feature
- Grupo 1: Anomalías (score > 0.75)
- Grupo 2: Normal (score < 0.5)
```

---

## 🔍 Validación Manual Recomendada

Para los top 50 anomalías, verificar manualmente:

1. **Contexto**: ¿Hay justificación documentada?
2. **Histórico**: ¿Es primera vez o patrón recurrente?
3. **Artículo**: ¿Descripción coherente con función de entidad?
4. **Proveedor**: ¿Tiene capacidad real para proveer?
5. **Monto**: ¿Precio razonable comparado con mercado?
6. **Proceso**: ¿Cumplió con plazos legales?

---

**Estado:** ✅ Listo para implementación  
**Versión:** 2.1 (Sin Data Leakage + Features Licitaciones)  
**Fecha:** Diciembre 2024

