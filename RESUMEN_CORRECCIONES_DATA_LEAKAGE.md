# Resumen de Correcciones - Data Leakage Eliminado

## 🔴 Problemas Críticos Encontrados y Corregidos

### 1. Data Leakage en Frecuencias Globales (FASE 3) - ⚠️ CRÍTICO
**Problema Original:**
```
GroupBy (classificationID) → Count(*) → classificationID_freq_global
```
Usaba TODOS los registros del dataset, incluyendo datos futuros.

**Corrección:**
- ❌ **FASE 3 ELIMINADA completamente**
- ✅ Confiar solo en frecuencias condicionadas por entidad (FASE 4)
- Si absolutamente necesario: usar enfoque acumulativo (ver Apéndice A)

**Impacto:** Evita que modelo vea el futuro (2024) al predecir pasado (2022).

---

### 2. Data Leakage en Features de Proveedor (FASE 6) - ⚠️ CRÍTICO
**Problema Original:**
```
GroupBy (idSupplier) → Count(*) → total_contratos_proveedor
```
Proveedor en 2022 conocía contratos de 2024.

**Corrección:**
```
Moving Aggregation EVENT-BASED 180 days backward
- Group by: idSupplier
- Include current row: NO
→ total_contratos_proveedor_180d (solo histórico)
```

**Impacto:** Proveedor solo ve su historia pasada, no futura.

---

### 3. Ventanas Móviles Mal Configuradas (FASE 5) - ⚠️ ALTO
**Problema Original:**
```
Moving Aggregation (30 días)
```
Ambiguo - por defecto KNIME usa ventanas ROW-BASED.

**Corrección:**
```
Moving Aggregation:
- Window Type: EVENT-BASED (no row-based)
- Event Column: dateCompra
- Window: 30 days BACKWARD
- Include current row: NO ← CRUCIAL
```

**Impacto:** Ventanas ahora son temporales correctas, no basadas en número de filas.

---

### 4. Missing Values Mal Manejados (FASE 10) - ⚠️ MEDIO
**Problema Original:**
```
days_since_last_purchase = -1  (primera compra)
```
Valor sin significado real.

**Corrección:**
```
days_since_last_purchase = 999 (valor alto, indica "hace mucho")
+ Feature adicional: is_first_purchase = 1 (bandera explícita)
```

**Impacto:** Modelo diferencia claramente primera compra vs anomalía.

---

### 5. Z-Scores Globales (FASE 8) - ⚠️ MEDIO
**Problema Original:**
```
GroupBy (classificationID) → Mean/Std de TODO el dataset
```
Usaba datos futuros para normalizar.

**Corrección:**
```
GroupBy (classificationID, periodo_mensual) → Mean/Std del MES
O
Moving Aggregation 180d → Mean histórica por entidad
```

**Impacto:** Normalización usa solo contexto temporal apropiado.

---

### 6. Periodo Mensual Mal Extraído (FASE 2.3) - ⚠️ BAJO
**Problema Original:**
```
substr($dateCompra$, 0, 7)
```
Asume que `dateCompra` es string, pero ya fue convertido a datetime.

**Corrección:**
```
Extract Date&Time Fields → year, month
String Manipulation → join(year, "-", lpad(month, 2, "0"))
```

**Impacto:** Extracción confiable del período mensual.

---

## ✅ Mejoras Agregadas

### 1. Feature: velocidad_compra (NUEVA) 🆕
```
velocidad_compra = (compras_ultimos_30d / 1) / media_compras_mensuales_historica
```
**Detecta:** Entidad comprando anormalmente rápido (aceleración).

### 2. Feature: es_proveedor_nuevo (NUEVA) 🆕
```
IF veces_comprado_este_proveedor <= 2 THEN 1 ELSE 0
```
**Detecta:** Proveedores nuevos o raros para cada entidad.

### 3. Feature: log_quantity (NUEVA) 🆕
```
log(quantityItem + 1)
```
**Justificación:** Cantidad tiene distribución muy sesgada (mediana=1, max=322,580).

### 4. Feature: is_first_purchase (NUEVA) 🆕
```
IF days_since_last_purchase >= 999 THEN 1 ELSE 0
```
**Reduce:** Falsos positivos de primera compra marcada como anomalía.

---

## 📊 Comparación: Antes vs Después

| Aspecto | ❌ Versión Original | ✅ Versión Corregida |
|---------|-------------------|---------------------|
| Frecuencias globales | Todas con data leakage | Eliminadas o acumulativas |
| Ventanas móviles | Ambiguas (row-based) | EVENT-BASED explícitas |
| Features de proveedor | Globales (leak) | Rolling 180d histórico |
| Z-scores cantidad | Global (leak) | Por mes o rolling |
| Missing values | -1 (sin sentido) | 999 + feature binaria |
| Total features | ~25 | ~26 (+ nuevas útiles) |
| Data leakage | ⚠️ PRESENTE | ✅ ELIMINADO |

---

## 🎯 Features Finales (31 features sin leakage)

### Tier 1 - Críticas (5)
1. `ratio_articulo_entidad` - Artículo raro para entidad
2. `ratio_proveedor_entidad` - Proveedor raro para entidad
3. `velocidad_compra` 🆕 - Aceleración
4. `cantidad_ratio_entidad` - Cantidad inusual
5. `days_since_last_purchase` - Frecuencia anormal

### Tier 2 - Muy Útiles (8)
6. `articulo_freq_entidad_mes`
7. `proveedor_freq_entidad_mes`
8. `total_compras_entidad_mes`
9. `compras_ultimos_30d`
10. `compras_ultimos_90d`
11. `distinct_articulos_30d`
12. `distinct_proveedores_30d`
13. `es_proveedor_nuevo` 🆕

### Tier 3 - Complementarias (18)
14-18. Temporales: hour, day_of_week, is_weekend, month, day_of_year
19. `quantityItem`
20. `log_quantity` 🆕
21. `cantidad_zscore_mes`
22. `total_contratos_proveedor_180d`
23. `num_entidades_proveedor_180d`
24. `concentracion_proveedor`
25. `is_first_purchase` 🆕
26. `articulo_freq_entidad_mes`
27-31. **Features de licitaciones** 🆕: `duracion_proceso_dias`, `es_fin_año_fiscal`, `log_num_items_tender`, `distinct_categorias_30d`, `ratio_compras_fin_año`

---

## ✅ Checklist de Implementación CORRECTA

### Configuración Moving Aggregation (CRÍTICO)
- [ ] Window Type = **EVENT-BASED** (no row-based)
- [ ] Event Column = `dateCompra`
- [ ] Direction = **BACKWARD**
- [ ] Include current row = **NO**
- [ ] Group by = Columna de agrupación apropiada

### Validación Anti-Leakage
- [ ] Ningún GroupBy usa todo el dataset sin filtro temporal
- [ ] Todas las agregaciones son backward-looking
- [ ] Sample check: registro 2022 solo ve datos pre-2022
- [ ] NO hay información del futuro en features del pasado

### Validación de Formato
- [ ] 31 features numéricas generadas (26 base + 5 licitaciones)
- [ ] NO hay columnas texto en output
- [ ] NO hay fechas en output (dateCompra, tenderStartDate, etc.)
- [ ] NO hay NaN o Inf después de missing value handling
- [ ] Todas features normalizadas o en rango razonable

---

## 🚀 Próximos Pasos

1. **Implementar pipeline corregido en KNIME** (3-4 horas)
2. **Validación exhaustiva** (verificar sample de diferentes fechas)
3. **Conectar a Isolation Forest** existente
4. **Obtener anomaly scores**
5. **Analizar anomalías detectadas** (join con dataset original)
6. **Validación manual** de casos extremos

---

## 📚 Archivos Actualizados

1. **`guia_feature_engineering_isolation_forest.md`** - Guía completa corregida (con apéndices)
2. **`RESUMEN_CORRECCIONES_DATA_LEAKAGE.md`** - Este documento

---

## ⚠️ Advertencias Finales

### NO hacer:
- ❌ Calcular estadísticas sobre TODO el dataset
- ❌ Usar ventanas row-based para datos temporales
- ❌ Incluir registro actual en agregaciones históricas
- ❌ Usar -1 o valores extremos para missing (preferir valores neutrales)

### SIEMPRE hacer:
- ✅ Ventanas móviles EVENT-BASED
- ✅ Direction = BACKWARD
- ✅ Include current row = NO
- ✅ Verificar sample de diferentes períodos temporales
- ✅ Crear features binarias explícitas para casos especiales

---

**Versión:** 2.1  
**Fecha:** Diciembre 2024  
**Estado:** ✅ Corregido - Listo para implementación  
**Actualización:** Agregadas 5 features específicas de licitaciones gubernamentales

