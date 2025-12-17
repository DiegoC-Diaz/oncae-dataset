# Plan: Feature Engineering para Isolation Forest - Dataset ONCAE

## Contexto

Dataset de licitaciones públicas ONCAE con 46,064 registros (nivel item). Objetivo: preparar features numéricas robustas para Isolation Forest que detecte:
- Compras anómalas para cada entidad compradora
- Precios atípicos (cuando esté disponible)
- Proveedores con comportamiento sospechoso
- Patrones de compra inusuales

## Estructura del Pipeline KNIME

### FASE 1: Preprocesamiento Inicial

#### 1.1 Lectura y Limpieza
- **CSV Reader**: Cargar `data/licitaciones_2024_oncae.csv` (encoding: Latin-1)
- **String Manipulation**: Limpiar espacios en blanco de columnas clave
- **Missing Value**: Verificar columnas críticas (buyerID, idSupplier, dateCompra)

#### 1.2 Conversión de Fechas
- **String to Date&Time**: Convertir `dateCompra` a formato datetime
  - Format: `yyyy-MM-dd'T'HH:mm:ssXXX` (ISO 8601)
- **String to Date&Time**: Convertir `tenderStartDate`, `tenderEndDate` si se usarán

### FASE 2: Feature Engineering Temporal (NO pasar fechas crudas)

#### 2.1 Extracción de Componentes Temporales
**Nodo: Extract Date&Time Fields**
- Input: `dateCompra` (datetime)
- Output columns:
  - `hour` (0-23)
  - `day_of_week` (1=Lunes, 7=Domingo)
  - `month` (1-12)
  - `day_of_year` (1-365)
  - `week_of_year` (1-52)

#### 2.2 Features Temporales Derivadas
**Nodo: Rule Engine**
- `is_weekend`: IF `day_of_week` >= 6 THEN 1 ELSE 0
- `is_month_end`: IF `day_of_month` >= 25 THEN 1 ELSE 0
- `quarter`: Calcular trimestre del año

#### 2.3 Crear Período Mensual (para agregaciones)
**Nodo: Extract Date&Time Fields** (si no se hizo antes)
- Extract: `year`, `month` de `dateCompra`

**Nodo: String Manipulation**
- `periodo_mensual`: `join($year$, "-", lpad(string($month$), 2, "0"))`
- Resultado: "2024-01"

### FASE 3: ~~Encoding de Categorías con Frequency Encoding~~ **ELIMINADA**

**⚠️ FASE 3 ELIMINADA POR DATA LEAKAGE**

Las frecuencias globales calculadas sobre todo el dataset causan data leakage severo (usar información del futuro). 

**Alternativa**: Confiar únicamente en frecuencias condicionadas por entidad (FASE 4), que son más robustas y no tienen leakage si se calculan correctamente.

Si absolutamente necesitas frecuencias globales, implementar con **cálculo acumulativo temporal** (ver Apéndice A al final del documento).

### FASE 4: Frecuencias Condicionadas por Entidad (CRÍTICO - Sin Leakage)

**⚠️ IMPORTANTE**: Estas agregaciones usan solo el período mensual actual, NO datos futuros. Es seguro porque cada registro solo ve su propio mes.

#### 4.1 Frecuencia Artículo por Entidad (Mensual - Seguro)
**Nodo: GroupBy #1**
- Group columns: 
  - `buyerID`
  - `classificationID`
  - `periodo_mensual`
- Aggregation: Count(*) → `articulo_freq_entidad_mes`
- **Nota**: Solo cuenta cuántas veces en ESE mes específico la entidad compró ese artículo

**Nodo: Joiner**
- Left table: Dataset original
- Right table: Resultado GroupBy
- Join columns: `buyerID`, `classificationID`, `periodo_mensual`
- Join mode: Left Outer Join

#### 4.2 Total Compras por Entidad (Mensual - Seguro)
**Nodo: GroupBy #2**
- Group columns:
  - `buyerID`
  - `periodo_mensual`
- Aggregation: Count(*) → `total_compras_entidad_mes`
- **Nota**: Total de compras de la entidad en ESE mes

**Nodo: Joiner**
- Join columns: `buyerID`, `periodo_mensual`
- Join mode: Left Outer Join

#### 4.3 Ratio Artículo por Entidad
**Nodo: Math Formula**
- `ratio_articulo_entidad`: `$articulo_freq_entidad_mes$ / $total_compras_entidad_mes$`

#### 4.4 Frecuencia Proveedor por Entidad (Mensual - Seguro)
**Nodo: GroupBy #3**
- Group columns:
  - `buyerID`
  - `idSupplier`
  - `periodo_mensual`
- Aggregation: Count(*) → `proveedor_freq_entidad_mes`
- **Nota**: Cuántas veces en ESE mes la entidad compró a ese proveedor

**Nodo: Joiner**
- Join columns: `buyerID`, `idSupplier`, `periodo_mensual`
- Join mode: Left Outer Join

#### 4.5 Ratio Proveedor por Entidad
**Nodo: Math Formula**
- `ratio_proveedor_entidad`: `$proveedor_freq_entidad_mes$ / $total_compras_entidad_mes$`
- **Interpretación**: Proporción de compras del mes que fueron a este proveedor

### FASE 5: Métricas Temporales de Comportamiento

#### 5.1 Ordenar por Entidad y Tiempo
**Nodo: Sorter**
- Sort columns:
  1. `buyerID` (ascending)
  2. `dateCompra` (ascending)

#### 5.2 Tiempo desde Última Compra
**Nodo: Lag Column**
- Group column: `buyerID`
- Lag column: `dateCompra`
- Lag: 1
- Output: `dateCompra_lag1`

**Nodo: Date&Time Difference**
- Start: `dateCompra_lag1`
- End: `dateCompra`
- Output: `days_since_last_purchase`
- Granularity: Days

#### 5.3 Ventanas Móviles - Compras Recientes (Sin Leakage)

**⚠️ CONFIGURACIÓN CRÍTICA EN KNIME**: Asegurar ventanas TIME-BASED, no ROW-BASED

**Nodo: Moving Aggregation #1 - Compras 30 días**
- **Window definition**: Event-based (no row-based)
- **Event column**: `dateCompra`
- **Window settings**:
  - Type: Backward
  - Size: 30 days
  - Include current row: No (solo histórico)
- **Group by**: `buyerID`
- **Aggregation**: Count(*) → `compras_ultimos_30d`
- **⚠️ Nota**: Excluir el registro actual para evitar contar la compra que estamos evaluando

**Nodo: Moving Aggregation #2 - Compras 90 días**
- Window: 90 days backward (event-based)
- Event column: `dateCompra`
- Group by: `buyerID`
- Include current row: No
- Aggregation: Count(*) → `compras_ultimos_90d`

#### 5.4 Diversidad de Artículos por Entidad (30 días - Sin Leakage)
**Nodo: Moving Aggregation #3**
- Window: 30 days backward (event-based)
- Event column: `dateCompra`
- Group by: `buyerID`
- Include current row: No
- Aggregation: Unique Count(`classificationID`) → `distinct_articulos_30d`
- **Interpretación**: ¿Cuántos tipos diferentes de artículos ha comprado en el último mes?

#### 5.5 Diversidad de Proveedores por Entidad (30 días - Sin Leakage)
**Nodo: Moving Aggregation #4**
- Window: 30 days backward (event-based)
- Event column: `dateCompra`
- Group by: `buyerID`
- Include current row: No
- Aggregation: Unique Count(`idSupplier`) → `distinct_proveedores_30d`
- **Interpretación**: ¿Cuántos proveedores diferentes ha usado en el último mes?

#### 5.6 Velocidad de Compra (Nueva Feature - Detecta Aceleración) 🆕

**Nodo: Moving Aggregation #5 - Media Histórica**
- Window: 180 days backward (6 meses histórico, sin incluir últimos 30d)
- Event column: `dateCompra`
- Group by: `buyerID`
- Aggregation: Count(*) / 6 → `media_compras_mensuales_historica`
- **Nota**: Normalizar a "compras por mes"

**Nodo: Math Formula**
- `velocidad_compra`: `($compras_ultimos_30d$ / 1) / $media_compras_mensuales_historica$`
- **Interpretación**: 
  - Valor > 2.0 → Compra aceleradamente (posible anomalía)
  - Valor < 0.5 → Compra desaceleradamente
  - Valor ≈ 1.0 → Comportamiento normal

### FASE 6: Features de Proveedor (Acumulativas - Sin Leakage)

**⚠️ CORRECCIÓN CRÍTICA**: Calcular features históricas del proveedor HASTA la fecha del registro.

#### 6.1 Total Contratos por Proveedor (Histórico hasta 30d atrás)
**Nodo: Moving Aggregation #6**
- Window: 180 days backward (event-based)
- Event column: `dateCompra`
- Group by: `idSupplier`
- Include current row: No
- Aggregation: Count(*) → `total_contratos_proveedor_180d`
- **Interpretación**: Cuántos contratos tuvo el proveedor en últimos 6 meses (sin incluir este)

#### 6.2 Número de Entidades que Compran a cada Proveedor (Histórico)
**Nodo: Moving Aggregation #7**
- Window: 180 days backward (event-based)
- Event column: `dateCompra`
- Group by: `idSupplier`
- Include current row: No
- Aggregation: Unique Count(`buyerID`) → `num_entidades_proveedor_180d`
- **Interpretación**: Cuántas entidades diferentes compraron a este proveedor en últimos 6 meses

#### 6.3 Concentración del Proveedor (Relativa)
**Nodo: Math Formula**
- `concentracion_proveedor`: `$num_entidades_proveedor_180d$ / 126`
- **Interpretación**: 
  - Valor < 0.05 → Proveedor concentrado en pocas entidades (posible anomalía)
  - Valor > 0.20 → Proveedor diversificado
- **Nota**: 126 = número total de entidades compradoras en el dataset

#### 6.4 Novedad del Proveedor para la Entidad 🆕
**Nodo: GroupBy #4**
- Group columns: `buyerID`, `idSupplier`
- Aggregation: Count(*) → `veces_comprado_este_proveedor`

**Nodo: Joiner**
- Join columns: `buyerID`, `idSupplier`

**Nodo: Math Formula**
- `es_proveedor_nuevo`: IF `$veces_comprado_este_proveedor$ <= 2` THEN 1 ELSE 0
- **Interpretación**: Bandera binaria indicando si es un proveedor nuevo/raro para esta entidad

### FASE 7: Features Específicas de Licitaciones Gubernamentales 🆕

**⚠️ NUEVA SECCIÓN**: Features diseñadas específicamente para detectar irregularidades en contratación pública

#### 7.1 Duración del Proceso de Licitación
**Nodo: Date&Time Difference**
- Start: `tenderStartDate`
- End: `dateCompra`
- Output: `duracion_proceso_dias`
- Granularity: Days

**Interpretación**: 
- Procesos muy rápidos (< 15 días) → Posible direccionamiento
- Procesos muy lentos (> 180 días) → Posible problema administrativo

**Nodo: Math Formula (opcional - normalizado)**
- `duracion_proceso_zscore`: Comparar con media por tipo de artículo

#### 7.2 Estacionalidad de Fin de Año Fiscal
**Nodo: Rule Engine**
- Rule 1: `$month$ >= 11 => 1` [es_fin_año_fiscal]
- Default: 0

**Interpretación**: 
- Detecta concentración de compras en nov-dic
- Común en gobierno: "gastar antes de perder presupuesto"
- Combinado con `velocidad_compra` alta → Fragmentación ilegal

#### 7.3 Complejidad de la Licitación (Items por Tender)
**Nodo: GroupBy #6**
- Group columns: `tenderID`
- Aggregation: Count(`itemID`) → `num_items_tender`

**Nodo: Joiner**
- Join column: `tenderID`

**Nodo: Math Formula**
- `log_num_items_tender`: `log($num_items_tender$ + 1)`
- **Justificación**: Licitaciones con demasiados ítems pueden ser agrupaciones irregulares

**Interpretación**:
- Valores altos → Tender complejo (normal para grandes proyectos)
- Combinado con proveedor concentrado → Posible irregularidad

#### 7.4 Diversidad de Clasificaciones por Entidad (30d)
**Nodo: Moving Aggregation #9**
- Window: 30 days backward (event-based)
- Event column: `dateCompra`
- Group by: `buyerID`
- Include current row: No
- Aggregation: Unique Count(`descriptionClassification`) → `distinct_categorias_30d`

**Interpretación**:
- Alta diversidad repentina → Entidad comprando fuera de su perfil habitual
- Detecta cambios bruscos en patrón de compra

#### 7.5 Ratio Compras Fin de Año
**Nodo: GroupBy #7**
- Group columns: `buyerID`, `year` (extract from dateCompra)
- Aggregation: Count(*) → `total_compras_año`

**Nodo: GroupBy #8**
- Group columns: `buyerID`, `year`
- Filter: `month >= 11` (solo nov-dic)
- Aggregation: Count(*) → `compras_fin_año`

**Nodo: Joiner** + **Math Formula**
- `ratio_compras_fin_año`: `$compras_fin_año$ / $total_compras_año$`

**Interpretación**:
- Ratio > 0.4 → 40%+ de compras anuales en últimos 2 meses (sospechoso)
- Detecta "apuro presupuestario" sistemático

### FASE 8: Features de Precio (cuando esté disponible)

**NOTA CRÍTICA**: `priceItemCompra` tiene 100% valores faltantes actualmente

**Cuando esté disponible:**

#### 8.1 Precio Unitario Normalizado por Artículo
**Nodo: GroupBy #9**
- Group columns: `classificationID`
- Aggregation:
  - Mean(`priceItemCompra`) → `precio_medio_articulo`
  - Std Dev(`priceItemCompra`) → `precio_std_articulo`

**Nodo: Joiner** + **Math Formula**
- `precio_zscore`: `($priceItemCompra$ - $precio_medio_articulo$) / $precio_std_articulo$`

#### 8.2 Precio Comparado con Histórico de Entidad
**Nodo: GroupBy #10**
- Group columns: `buyerID`, `classificationID`
- Aggregation: Mean(`priceItemCompra`) → `precio_medio_entidad_articulo`

**Nodo: Math Formula**
- `precio_ratio_entidad`: `$priceItemCompra$ / $precio_medio_entidad_articulo$`
- Interpretación: >1.5 puede ser anómalo

### FASE 9: Features de Cantidad (Con Protección contra Leakage)

**⚠️ ESTRATEGIA**: Usar agregaciones por período mensual (seguro) en vez de global

#### 9.1 Cantidad Normalizada por Artículo (Por Mes)
**Nodo: GroupBy #11**
- Group columns: `classificationID`, `periodo_mensual`
- Aggregation:
  - Mean(`quantityItem`) → `cantidad_media_articulo_mes`
  - Std Dev(`quantityItem`) → `cantidad_std_articulo_mes`

**Nodo: Joiner**
- Join columns: `classificationID`, `periodo_mensual`

**Nodo: Math Formula**
- `cantidad_zscore_mes`: IF `$cantidad_std_articulo_mes$ > 0` THEN `($quantityItem$ - $cantidad_media_articulo_mes$) / $cantidad_std_articulo_mes$` ELSE 0
- **Protección**: División por cero manejada
- **Interpretación**: Cuántas desviaciones estándar se aleja de lo normal PARA ESE MES

#### 9.2 Cantidad Comparada con Histórico de Entidad (Rolling 6 meses)
**Nodo: Moving Aggregation #10**
- Window: 180 days backward (event-based)
- Event column: `dateCompra`
- Group by: `buyerID`, `classificationID`
- Include current row: No
- Aggregation: Mean(`quantityItem`) → `cantidad_media_entidad_articulo_historica`

**Nodo: Math Formula**
- `cantidad_ratio_entidad`: IF `$cantidad_media_entidad_articulo_historica$ > 0` THEN `$quantityItem$ / $cantidad_media_entidad_articulo_historica$` ELSE 1
- **Interpretación**: 
  - Valor > 2.0 → Cantidad inusualmente alta
  - Valor < 0.5 → Cantidad inusualmente baja
- **Protección**: Si no hay histórico (entidad nueva), ratio = 1 (neutral)

#### 9.3 Cantidad Absoluta Normalizada
**Nodo: Column Expressions** (o Math Formula)
- `log_quantity`: `log($quantityItem$ + 1)`
- **Justificación**: La cantidad tiene distribución muy sesgada (mediana=1, máximo=322,580)
- **Transformación logarítmica** ayuda a Isolation Forest a manejar mejor el rango extremo

### FASE 10: Selección de Features para Isolation Forest

#### 10.1 Columnas a Incluir (todas numéricas)

**Features temporales (5):**
- `hour`
- `day_of_week`
- `is_weekend`
- `month`
- `day_of_year`

**Frecuencias condicionadas por entidad (5 - CRÍTICAS):**
- `articulo_freq_entidad_mes`
- `ratio_articulo_entidad`
- `proveedor_freq_entidad_mes`
- `ratio_proveedor_entidad`
- `total_compras_entidad_mes`

**Métricas temporales de comportamiento (6):**
- `days_since_last_purchase`
- `compras_ultimos_30d`
- `compras_ultimos_90d`
- `distinct_articulos_30d`
- `distinct_proveedores_30d`
- `velocidad_compra` 🆕

**Features de proveedor (4):**
- `total_contratos_proveedor_180d`
- `num_entidades_proveedor_180d`
- `concentracion_proveedor`
- `es_proveedor_nuevo` 🆕

**Features de cantidad (4):**
- `quantityItem` (original)
- `log_quantity` 🆕
- `cantidad_zscore_mes`
- `cantidad_ratio_entidad`

**Features específicas de licitaciones (5) 🆕:**
- `duracion_proceso_dias`
- `es_fin_año_fiscal`
- `log_num_items_tender`
- `distinct_categorias_30d`
- `ratio_compras_fin_año`

**Features de precio (cuando estén disponibles):**
- `precio_zscore`
- `precio_ratio_entidad`

#### 10.2 Nodo: Column Filter
- Include: Solo las columnas listadas arriba
- Exclude: Todas las demás (especialmente fechas crudas, IDs, nombres)

### FASE 11: Normalización Final y Limpieza

#### 11.1 Manejo de Missing Values (Estrategia Mejorada)
**Nodo: Missing Value**

**Para primera compra (sin histórico):**
- `days_since_last_purchase`: Reemplazar NaN con **999** (valor alto = mucho tiempo sin comprar = primera vez)
- `compras_ultimos_30d`: NaN → **0** (no hay histórico)
- `compras_ultimos_90d`: NaN → **0**
- `distinct_articulos_30d`: NaN → **0**
- `distinct_proveedores_30d`: NaN → **0**
- `velocidad_compra`: NaN → **1.0** (neutral, sin histórico para comparar)

**Para agregaciones con pocos datos:**
- `cantidad_media_entidad_articulo_historica`: NaN → usar media global de `quantityItem`
- `media_compras_mensuales_historica`: NaN → usar mediana global

**Para z-scores con std=0:**
- Ya manejado en fórmulas con condicional IF

**Feature adicional - Primera compra:**
**Nodo: Rule Engine**
- `is_first_purchase`: IF `$days_since_last_purchase$ >= 999` THEN 1 ELSE 0
- **Justificación**: Marcar explícitamente primeras compras para el modelo

#### 11.2 Validación de Datos
**Nodo: Row Filter** (opcional pero recomendado)
- Filtrar registros con menos de 30 días de historia si quieres enfocarte en anomalías de entidades establecidas
- O mantener todos y dejar que `is_first_purchase` ayude al modelo

#### 11.3 Normalización Selectiva
**Nodo: Normalizer #1 - Features con rango muy variable**
- Columns:
  - `days_since_last_purchase`
  - `compras_ultimos_30d`
  - `compras_ultimos_90d`
  - `total_contratos_proveedor_180d`
  - `quantityItem`
  - `log_quantity`
- Method: **Min-Max Normalization (0-1)**

**Features que NO necesitan normalización (ya en 0-1):**
- `ratio_articulo_entidad` (ya es ratio)
- `ratio_proveedor_entidad` (ya es ratio)
- `concentracion_proveedor` (ya es ratio)
- `is_weekend` (binario)
- `is_first_purchase` (binario)
- `es_proveedor_nuevo` (binario)

**Nodo: Normalizer #2 - Features temporales cíclicas**
- `hour`: Normalizar a [0, 1]
- `day_of_week`: Normalizar a [0, 1]
- `month`: Normalizar a [0, 1]
- `day_of_year`: Normalizar a [0, 1]

### FASE 12: Exportar para Isolation Forest

#### 12.1 Guardar Features Procesadas
**Nodo: CSV Writer**
- File: `data/features_isolation_forest.csv`
- Incluir header
- Encoding: UTF-8

#### 12.2 Metadata para Interpretación
**Nodo: CSV Writer**
- File: `data/feature_names.csv`
- Lista de features con descripción
- Útil para interpretar anomalías detectadas

---

## Features Finales Esperadas (CORREGIDAS - Sin Data Leakage)

**Total: ~31 features numéricas (sin precio)**

| Categoría | Features | Cantidad |
|-----------|----------|----------|
| Temporales | hour, day_of_week, is_weekend, month, day_of_year | 5 |
| Frecuencias condicionadas | articulo_freq_entidad_mes, ratio_articulo_entidad, proveedor_freq_entidad_mes, ratio_proveedor_entidad, total_compras_entidad_mes | 5 |
| Métricas temporales | days_since_last_purchase, compras_ultimos_30d, compras_ultimos_90d, distinct_articulos_30d, distinct_proveedores_30d, velocidad_compra | 6 |
| Proveedor | total_contratos_proveedor_180d, num_entidades_proveedor_180d, concentracion_proveedor, es_proveedor_nuevo | 4 |
| Cantidad | quantityItem, log_quantity, cantidad_zscore_mes, cantidad_ratio_entidad | 4 |
| **Licitaciones 🆕** | **duracion_proceso_dias, es_fin_año_fiscal, log_num_items_tender, distinct_categorias_30d, ratio_compras_fin_año** | **5** |
| Banderas binarias | is_first_purchase, is_weekend, es_proveedor_nuevo, es_fin_año_fiscal (ya contados arriba) | - |
| Precio (futuro) | precio_zscore, precio_ratio_entidad | 2 |

**✅ Cambios principales vs versión original:**
- ❌ Eliminadas frecuencias globales (data leakage)
- ✅ Agregada `velocidad_compra` (detecta aceleración)
- ✅ Agregada `es_proveedor_nuevo` (bandera binaria)
- ✅ Agregada `log_quantity` (maneja distribución sesgada)
- ✅ Agregada `is_first_purchase` (explícita primera compra)
- ✅ **Agregadas 5 features específicas de licitaciones gubernamentales** 🆕
- ✅ Todas las agregaciones son históricas o del período actual (sin leakage)

---

## Consideraciones Importantes

### Reglas de Oro para Isolation Forest (ACTUALIZADAS)

1. ❌ **NUNCA** pasar `dateCompra`, `tenderStartDate`, etc. como features directamente
2. ❌ **NUNCA** usar One-Hot Encoding para IDs con alta cardinalidad (3,787 proveedores, etc.)
3. ❌ **NUNCA** pasar columnas categóricas sin encoding
4. ❌ **NUNCA** calcular agregaciones sobre TODO el dataset (data leakage) 🆕
5. ❌ **NUNCA** usar información del futuro para predecir el presente 🆕
6. ✅ **SIEMPRE** usar frecuencias condicionadas por entidad
7. ✅ **SIEMPRE** usar ventanas móviles TIME-BASED (no row-based) 🆕
8. ✅ **SIEMPRE** calcular agregaciones solo con datos históricos (backward) 🆕
9. ✅ **SIEMPRE** normalizar antes de Isolation Forest
10. ✅ **SIEMPRE** asegurar que features reflejan "qué es normal PARA ESA ENTIDAD"
11. ✅ **SIEMPRE** excluir el registro actual en ventanas móviles 🆕

### Problema de priceItemCompra

- **Estado actual**: 100% missing values en el dataset
- **Estrategia**: Implementar pipeline completo SIN features de precio
- **Futuro**: Cuando esté disponible, agregar FASE 7 completa
- **No bloquear**: El análisis puede proceder sin precio, enfocándose en patrones de comportamiento

### Interpretación de Anomalías

Una vez Isolation Forest devuelva anomaly scores:

- **Score alto** (cercano a 1 o -1 según implementación) = Anomalía detectada
- **Revisar qué features contribuyeron**:
  - `ratio_articulo_entidad` muy bajo → artículo nuevo/raro para esa entidad
  - `days_since_last_purchase` muy bajo → compra demasiado frecuente
  - `distinct_articulos_30d` muy alto → diversidad inusual de compras
  - `ratio_proveedor_entidad` muy bajo → proveedor nuevo/raro para esa entidad
  - `concentracion_proveedor` muy bajo → proveedor concentrado (sospechoso)
  - `cantidad_ratio_entidad` > 2 → cantidad inusualmente alta

### Interpretación de Anomalías Específicas de Licitaciones Gubernamentales 🆕

**Patrones de Irregularidad Comunes en Contratación Pública:**

| Anomalía Detectada | Features Contribuyentes | Interpretación | Acción |
|-------------------|-------------------------|----------------|---------|
| **Fragmentación Ilegal** | `velocidad_compra` > 3.0<br>`es_fin_año_fiscal` = 1<br>`duracion_proceso_dias` < 10 | Dividir compra grande en múltiples pequeñas para evitar licitación pública formal | 🔴 Revisar manualment |
| **Direccionamiento** | `es_proveedor_nuevo` = 1<br>`concentracion_proveedor` < 0.05<br>`duracion_proceso_dias` < 15 | Proceso rápido con proveedor nuevo concentrado en una entidad | 🔴 Alta prioridad |
| **Compra Fuera de Perfil** | `ratio_articulo_entidad` < 0.01<br>`distinct_categorias_30d` muy alto | Entidad comprando artículo inusual para su función | 🟡 Verificar justificación |
| **Apuro Presupuestario** | `ratio_compras_fin_año` > 0.5<br>`velocidad_compra` > 2.5<br>`mes` = 12 | 50%+ de compras anuales en últimos meses | 🟡 Común pero revisar patrones |
| **Proveedor Monopolístico** | `ratio_proveedor_entidad` > 0.6<br>`num_entidades_proveedor_180d` < 3 | Entidad compra mayoría a un proveedor con poco alcance | 🟠 Posible favoritismo |
| **Licitación Compleja Sospechosa** | `log_num_items_tender` alto<br>`concentracion_proveedor` bajo<br>`duracion_proceso_dias` < 20 | Muchos ítems diversos, proceso rápido, proveedor concentrado | 🔴 Posible agrupación irregular |
| **Cantidad Anormal** | `cantidad_ratio_entidad` > 3.0<br>`es_fin_año_fiscal` = 1 | Compra 3x mayor que promedio al fin de año | 🟠 Verificar inventario |

**Combinaciones de Alto Riesgo:**

1. **"Trifecta Sospechosa"**:
   - `es_proveedor_nuevo` = 1 
   - `duracion_proceso_dias` < 15
   - `es_fin_año_fiscal` = 1
   - **Interpretación**: Proveedor nuevo, proceso rápido, fin de año → Máxima prioridad

2. **"Patrón de Fragmentación"**:
   - `velocidad_compra` > 3.0
   - `ratio_compras_fin_año` > 0.4
   - `log_num_items_tender` bajo (muchas licitaciones pequeñas)
   - **Interpretación**: Múltiples compras pequeñas rápidas → Posible evasión de límites

3. **"Monopolio Direccionado"**:
   - `ratio_proveedor_entidad` > 0.5
   - `concentracion_proveedor` < 0.05
   - `distinct_articulos_30d` alto pero siempre mismo proveedor
   - **Interpretación**: Un proveedor provee todo a una entidad → Favorit

### Validación del Pipeline

Antes de pasar a Isolation Forest, verificar:

**Validación de formato:**
1. ✅ **NO** hay columnas no numéricas
2. ✅ **NO** hay fechas crudas (dateCompra, tenderStartDate, etc.)
3. ✅ Rangos de valores normalizados están en [0, 1] o [-3, 3]
4. ✅ Todas las features tienen varianza > 0
5. ✅ **NO** hay valores infinitos o NaN (después de missing value handling)
6. ✅ Número de features entre 20-30 (evitar curse of dimensionality)

**Validación anti-data leakage:** 🆕
7. ✅ Todas las agregaciones son backward-looking (históricas)
8. ✅ Moving Aggregations configuradas como EVENT-BASED, no row-based
9. ✅ "Include current row" = NO en todas las ventanas móviles
10. ✅ No hay GroupBy sobre todo el dataset sin filtro temporal
11. ✅ Features de un registro en 2022 NO usan datos de 2023-2024

**Prueba de sanidad (sample check):**
- Tomar un registro de enero 2022
- Verificar que `compras_ultimos_30d` solo cuenta compras de diciembre 2021
- Verificar que `total_contratos_proveedor_180d` solo usa datos previos a enero 2022

---

## Archivos Generados

1. **`features_isolation_forest.csv`** - Dataset procesado listo para modelo
2. **`feature_names.csv`** - Metadata de features con descripciones
3. **`workflow_oncae_feature_engineering.knwf`** - Workflow KNIME completo

---

## Próximos Pasos (Post-Isolation Forest)

1. Conectar output de este pipeline al nodo Isolation Forest existente
2. Obtener anomaly scores para cada registro
3. Filtrar registros con score > umbral (ej: 0.7 o percentil 95)
4. Joinear anomalías con dataset original para ver detalles (nombres, descripciones)
5. Análisis de anomalías: ¿qué features causaron la detección?
6. Validación manual de casos extremos
7. Ajustar umbral según necesidades de negocio

---

## Diagrama de Flujo KNIME (CORREGIDO - Sin Leakage)

```
CSV Reader (licitaciones_2024_oncae.csv)
   ↓
String to Date&Time (dateCompra)
   ↓
Extract Date&Time Fields (year, month, hour, day_of_week, day_of_year)
   ↓
Rule Engine (is_weekend)
   ↓
String Manipulation (periodo_mensual = "YYYY-MM")
   ↓
[BRANCH A: Frecuencias Condicionadas - SEGURAS]
   GroupBy (buyerID, classificationID, periodo_mensual) → Joiner
   GroupBy (buyerID, periodo_mensual) → Joiner
   GroupBy (buyerID, idSupplier, periodo_mensual) → Joiner
   Math Formula (ratios)
   ↓
[BRANCH B: Métricas Temporales - BACKWARD ONLY]
   Sorter (buyerID, dateCompra)
   Lag Column → Date&Time Difference (days_since_last_purchase)
   Moving Aggregation EVENT-BASED 30d (compras, diversidad artículos/proveedores)
   Moving Aggregation EVENT-BASED 90d
   Moving Aggregation EVENT-BASED 180d (media histórica)
   Math Formula (velocidad_compra)
   ↓
[BRANCH C: Features de Proveedor - HISTÓRICOS]
   Moving Aggregation EVENT-BASED 180d por idSupplier (contratos, entidades)
   Math Formula (concentración)
   GroupBy (buyerID, idSupplier) → es_proveedor_nuevo
   ↓
[BRANCH D: Features de Cantidad - POR MES]
   GroupBy (classificationID, periodo_mensual) → z-score
   Moving Aggregation 180d (buyerID, classificationID) → ratio histórico
   Math Formula (log_quantity)
   ↓
[MERGE A + B + C + D]
   ↓
Column Filter (solo features numéricas, excluir IDs/fechas)
   ↓
Missing Value Handler (estrategia específica por feature)
   ↓
Rule Engine (is_first_purchase)
   ↓
Normalizer selectivo (Min-Max solo para features de rango variable)
   ↓
Validation (verificar no NaN, no Inf, varianza > 0)
   ↓
CSV Writer (features_isolation_forest.csv)
   ↓
Isolation Forest Learner → Predictor → Anomaly Scores
```

---

## Notas Finales

### Características del Dataset
- Dataset tiene **46,064 filas** (nivel item)
- **126 entidades compradoras** diferentes
- **3,787 proveedores** únicos
- Granularidad temporal: **mensual** (3 años de datos esperados)
- Features diseñadas para detectar **comportamiento anómalo POR ENTIDAD**
- Pipeline puede ejecutarse sin precios (FASE 7 opcional)

### Mejoras Implementadas en v2.1
- ✅ **Eliminado data leakage** de frecuencias globales
- ✅ **Ventanas móviles correctas** (event-based, backward only)
- ✅ **Features acumulativas** para proveedor
- ✅ **Agregaciones por mes** en vez de globales
- ✅ **Nuevas features base**: velocidad_compra, es_proveedor_nuevo, log_quantity, is_first_purchase
- ✅ **5 Features específicas de licitaciones gubernamentales** 🆕:
  - duracion_proceso_dias
  - es_fin_año_fiscal
  - log_num_items_tender
  - distinct_categorias_30d
  - ratio_compras_fin_año
- ✅ **Mejor manejo de missing values** (estrategia específica)
- ✅ **Normalización selectiva** (no todo junto)
- ✅ **Patrones de irregularidad documentados** (fragmentación, direccionamiento, etc.)

### Tiempo Estimado de Implementación en KNIME
- Preprocesamiento (FASE 1-2): 30 min
- Frecuencias condicionadas (FASE 4): 45 min
- Métricas temporales (FASE 5): 60 min (más complejo)
- Features de proveedor (FASE 6): 30 min
- Features de licitaciones (FASE 7): 30 min 🆕
- Features de cantidad (FASE 9): 30 min
- Limpieza y normalización (FASE 11): 30 min
- **Total estimado**: 4-5 horas para pipeline completo

### Próximo Paso Inmediato
1. Implementar FASE 1-2 (preprocesamiento)
2. Implementar FASE 4 (frecuencias condicionadas) - **LA MÁS CRÍTICA**
3. Validar que funcionan correctamente antes de continuar
4. Implementar FASE 5 (métricas temporales) - requiere cuidado especial
5. Implementar resto de fases
6. Validación completa anti-leakage
7. Conectar a Isolation Forest

---

## APÉNDICE A: Implementar Frecuencias Globales Acumulativas (Opcional)

**⚠️ SOLO si necesitas frecuencias globales** (no recomendado, pero aquí está la forma correcta):

### Enfoque 1: Loop Temporal en KNIME

```
1. Table Row to Variable (obtener rango de fechas)
2. Chunk Loop Start (por cada registro)
   ↓
3. Variable to Table Row (fecha_actual del registro)
   ↓
4. Row Filter (dateCompra < fecha_actual)  ← Solo datos previos
   ↓
5. GroupBy (classificationID)
   - Count(*) → classificationID_freq_acumulada
   ↓
6. Joiner (con registro actual)
   ↓
7. Loop End (concatenar resultados)
```

**Problema**: MUY lento para 46K registros (horas de procesamiento).

### Enfoque 2: Ranking Acumulativo (Más Eficiente)

```
1. Sorter (classificationID, dateCompra)
2. Rank → asigna ranking secuencial por classificationID
3. El ranking = frecuencia acumulada hasta ese punto
```

**Ventaja**: Rápido, sin loops.
**Desventaja**: Menos flexible.

### ¿Realmente lo necesitas?

En la mayoría de casos, **NO**. Las frecuencias condicionadas por entidad son más poderosas porque:
- Capturan "qué es raro PARA ESA ENTIDAD" (el objetivo)
- No tienen data leakage si se hacen por período mensual
- Son más interpretables

---

## APÉNDICE B: Configuración Detallada de Moving Aggregation en KNIME

### Paso a Paso para Evitar Errores Comunes

**Nodo: Moving Aggregation**

1. **Pestaña "Window"**:
   - Window Type: **Event-based** (no Row-based)
   - Event Column: `dateCompra`
   - Window Definition: **Backward**
   - Window Length: `30` (días, no filas)
   - Unit: **Days**

2. **Pestaña "Groups"**:
   - Group columns: `buyerID` (o la columna de agrupación)
   - ✅ Check "Use group column"

3. **Pestaña "Aggregation"**:
   - Select column: (la columna a agregar)
   - Aggregation method: Count, Mean, Unique Count, etc.
   - Output column name: Especificar nombre descriptivo

4. **Pestaña "Advanced"**:
   - ❌ **Include current row**: NO (crucial para evitar leakage)
   - Trigger column: `dateCompra`

### Verificación Visual

Después de configurar:
1. Ejecutar nodo
2. Table View → ordenar por `buyerID`, `dateCompra`
3. Verificar que los conteos solo incluyen registros PREVIOS
4. Primera fila por entidad debe tener conteo = 0 (sin histórico)

---

## APÉNDICE C: Checklist de Implementación

### Antes de Empezar
- [ ] Dataset cargado correctamente (46,064 filas)
- [ ] Encoding Latin-1 configurado
- [ ] Columna `dateCompra` convertida a Date&Time

### Durante Implementación
- [ ] Todos los GroupBy tienen join correspondiente
- [ ] Todas las Moving Aggregation son EVENT-BASED
- [ ] "Include current row" = NO en ventanas móviles
- [ ] Missing values manejados apropiadamente
- [ ] Features binarias (is_weekend, etc.) creadas correctamente

### Antes de Isolation Forest
- [ ] ✅ 26 features numéricas generadas
- [ ] ✅ NO hay columnas de texto en output
- [ ] ✅ NO hay fechas en output
- [ ] ✅ NO hay NaN o Inf
- [ ] ✅ Todas features normalizadas o en rango razonable
- [ ] ✅ Validación anti-leakage pasada
- [ ] ✅ Sample check realizado (registro 2022 vs 2024)

### Después de Isolation Forest
- [ ] Anomaly scores generados
- [ ] Join con dataset original (para nombres, descripciones)
- [ ] Filtrar top anomalías (percentil 95+)
- [ ] Análisis de features que causaron la anomalía
- [ ] Validación manual de casos extremos

---

## APÉNDICE D: Resolución de Problemas Comunes

### Problema 1: "Moving Aggregation devuelve todo NULL"
**Causa**: Configuración row-based en vez de event-based  
**Solución**: Cambiar Window Type a "Event-based", especificar Event Column

### Problema 2: "Division by zero en z-score"
**Causa**: `std_dev = 0` para algunos grupos  
**Solución**: Usar fórmula condicional: `IF $std$ > 0 THEN ... ELSE 0`

### Problema 3: "Joiner devuelve menos filas que dataset original"
**Causa**: Inner join en vez de Left Outer Join  
**Solución**: En configuración de Joiner, seleccionar "Left Outer Join"

### Problema 4: "Normalizer falla con valores infinitos"
**Causa**: División por cero no manejada antes  
**Solución**: Ejecutar Missing Value handler antes de Normalizer

### Problema 5: "Primera compra siempre sale como anomalía"
**Causa**: Missing values interpretados como anómalos  
**Solución**: 
- Crear feature explícita `is_first_purchase`
- Reemplazar NaN con valores neutrales (no extremos)

---

## APÉNDICE E: Orden de Importancia de Features (Estimado)

Basado en experiencia con Isolation Forest en detección de anomalías en licitaciones gubernamentales:

**🥇 Tier 1 - Críticas (mayor poder discriminativo):**
1. `ratio_articulo_entidad` - Detecta artículos raros para la entidad
2. `ratio_proveedor_entidad` - Detecta proveedores raros para la entidad
3. `velocidad_compra` - Detecta aceleración anormal
4. `cantidad_ratio_entidad` - Detecta cantidades inusuales
5. `es_proveedor_nuevo` 🆕 - Proveedor nuevo para la entidad (alto riesgo)

**🥈 Tier 2 - Muy Útiles (licitaciones):**
6. `duracion_proceso_dias` 🆕 - Procesos anormalmente rápidos/lentos
7. `concentracion_proveedor` - Detecta proveedores sospechosos
8. `ratio_compras_fin_año` 🆕 - Apuro presupuestario
9. `days_since_last_purchase` - Detecta frecuencia anormal
10. `distinct_articulos_30d` - Detecta diversidad inusual

**🥉 Tier 3 - Complementarias:**
11. `es_fin_año_fiscal` 🆕 - Contexto temporal crítico
12. `log_num_items_tender` 🆕 - Complejidad de licitación
13. `distinct_categorias_30d` 🆕 - Diversidad de categorías
14. `compras_ultimos_30d` / `90d` - Contexto de actividad
15. `log_quantity` - Maneja valores extremos
16. `total_compras_entidad_mes` - Tamaño de la entidad
17. `num_entidades_proveedor_180d` - Alcance del proveedor

**🏅 Tier 4 - Soporte:**
18-22. Features temporales (hour, day_of_week, month, etc.)
23. `is_first_purchase` - Reduce falsos positivos
24-31. Otras features contextuales

Después de entrenar Isolation Forest, puedes verificar la importancia real usando:
- **Feature Importance** del modelo (si está disponible)
- **SHAP values** para interpretar contribución por feature

---

*Documento generado para el proyecto ONCAE_EDA*  
*Última actualización: Diciembre 2024*  
*Versión: 2.1 - Corregida (Sin Data Leakage + Features Licitaciones)*  
*Total features: 31 (26 base + 5 licitaciones gubernamentales)*

