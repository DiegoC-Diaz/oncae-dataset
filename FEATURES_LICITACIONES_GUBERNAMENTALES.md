# Features Específicas para Licitaciones Gubernamentales

## 🎯 Propósito

Este documento describe las 5 features adicionales diseñadas específicamente para detectar irregularidades comunes en licitaciones públicas y contratación gubernamental.

---

## 📊 Features Implementadas

### 1. duracion_proceso_dias

**Cálculo:**
```
Date&Time Difference (tenderStartDate → dateCompra)
```

**Interpretación:**
- **< 15 días**: Proceso sospechosamente rápido → Posible direccionamiento
- **15-90 días**: Rango normal para compras menores
- **> 180 días**: Proceso inusualmente lento → Problemas administrativos

**Uso en Isolation Forest:**
Detecta procesos que no siguen los tiempos estándar establecidos por normativa.

**Combinación de alto riesgo:**
- `duracion_proceso_dias` < 10 
- `es_proveedor_nuevo` = 1
- → **Direccionamiento acelerado**

---

### 2. es_fin_año_fiscal

**Cálculo:**
```
IF month >= 11 THEN 1 ELSE 0
```

**Interpretación:**
- **1**: Compra realizada en nov-dic (fin de año fiscal)
- **0**: Compra en otros meses

**Contexto gubernamental:**
En Honduras y la mayoría de países, el año fiscal cierra en diciembre. Es común que entidades aceleren compras para no perder presupuesto no ejecutado.

**Uso en Isolation Forest:**
Banderade contexto temporal. No es anómalo per se, pero combinado con otras features indica patrones sospechosos.

**Combinación de alto riesgo:**
- `es_fin_año_fiscal` = 1
- `velocidad_compra` > 3.0
- `ratio_compras_fin_año` > 0.5
- → **Fragmentación ilegal para gastar presupuesto**

---

### 3. log_num_items_tender

**Cálculo:**
```
1. GroupBy (tenderID) → Count(itemID) → num_items_tender
2. log(num_items_tender + 1)
```

**Interpretación:**
- **Bajo (< 1.0)**: Licitación simple (1-2 ítems) - Normal
- **Medio (1.0-3.0)**: Licitación estándar (3-20 ítems) - Normal
- **Alto (> 3.0)**: Licitación compleja (20+ ítems) - Requiere análisis

**Uso en Isolation Forest:**
Detecta licitaciones inusualmente complejas que pueden ser:
- Agrupación legítima (ej: compra anual de suministros)
- Agrupación irregular (para favorecer proveedor específico)

**Combinación de alto riesgo:**
- `log_num_items_tender` > 3.0 (muchos ítems diversos)
- `concentracion_proveedor` < 0.05 (proveedor concentrado)
- `duracion_proceso_dias` < 20 (proceso rápido)
- → **Posible licitación diseñada para proveedor específico**

**Nota técnica:** 
Usamos log porque la distribución es muy sesgada (la mayoría son 1-5 ítems, pero algunas tienen 100+).

---

### 4. distinct_categorias_30d

**Cálculo:**
```
Moving Aggregation (30 days backward, event-based)
- Group by: buyerID
- Aggregation: Unique Count(descriptionClassification)
```

**Interpretación:**
- **Bajo (1-3)**: Entidad comprando categorías consistentes - Normal
- **Medio (4-8)**: Entidad con perfil diverso - Normal
- **Alto (> 10)**: Diversidad inusual - Revisar

**Uso en Isolation Forest:**
Detecta cambios bruscos en el perfil de compra de una entidad.

**Ejemplo normal:**
```
Hospital Regional:
- Usualmente compra: medicamentos, equipos médicos, alimentos
- distinct_categorias_30d: 3-5 (normal para hospital)
```

**Ejemplo anómalo:**
```
Hospital Regional de repente compra:
- Medicamentos + Construcción + Vehículos + Tecnología + Mobiliario
- distinct_categorias_30d: 12 (muy inusual)
→ Posible compra fuera de perfil o fragmentación
```

**Combinación de alto riesgo:**
- `distinct_categorias_30d` > percentil 90 de esa entidad
- `velocidad_compra` > 2.0
- → **Compras aceleradas fuera de perfil habitual**

---

### 5. ratio_compras_fin_año

**Cálculo:**
```
1. GroupBy (buyerID, year) → Count(*) → total_compras_año
2. GroupBy (buyerID, year) WHERE month >= 11 → Count(*) → compras_fin_año
3. compras_fin_año / total_compras_año
```

**Interpretación:**
- **< 0.20**: 20% o menos en nov-dic - Distribución balanceada
- **0.20-0.35**: Rango normal (ligera aceleración fin de año)
- **> 0.40**: 40%+ en nov-dic - Apuro presupuestario significativo
- **> 0.60**: 60%+ en nov-dic - Apuro presupuestario extremo

**Uso en Isolation Forest:**
Detecta entidades con patrón sistemático de gastar al final del año.

**Contexto cultural gubernamental:**
"Úsalo o piérdelo" - Presupuesto no ejecutado puede recortarse el próximo año, incentivando gasto acelerado en diciembre.

**No siempre es ilegal, pero puede indicar:**
- Mala planificación administrativa
- Fragmentación ilegal (dividir compras grandes)
- Compras innecesarias para justificar presupuesto

**Combinación de alto riesgo:**
- `ratio_compras_fin_año` > 0.5 (50%+ de compras en 2 meses)
- `velocidad_compra` > 3.0 (aceleración anormal)
- `distinct_articulos_30d` alto (comprando de todo)
- → **"Gastón de diciembre" - revisar necesidad real**

---

## 🎯 Patrones de Irregularidad Detectables

### Patrón 1: Fragmentación Ilegal

**Definición**: Dividir una compra grande en múltiples pequeñas para evitar licitación pública formal.

**Features clave:**
```
velocidad_compra > 3.0
es_fin_año_fiscal = 1
duracion_proceso_dias < 10
ratio_compras_fin_año > 0.5
```

**Ejemplo:**
```
Alcaldía compró:
- 15 compras de "computadoras" en diciembre
- Cada una L. 49,000 (justo bajo límite L. 50,000)
- Total: L. 735,000 (debería ser licitación pública)
- Procesadas en 5-8 días cada una
```

---

### Patrón 2: Direccionamiento

**Definición**: Diseñar proceso para favorecer proveedor específico.

**Features clave:**
```
duracion_proceso_dias < 15
es_proveedor_nuevo = 1
concentracion_proveedor < 0.05
log_num_items_tender alto + categorías muy específicas
```

**Ejemplo:**
```
Licitación con 25 ítems muy específicos:
- "Laptop marca X modelo Y con specs exactas"
- Solo un proveedor puede cumplir todas las especificaciones
- Proceso completado en 12 días
- Proveedor nueva relación con esta entidad
```

---

### Patrón 3: Apuro Presupuestario Sistemático

**Definición**: Entidad que consistentemente gasta mayoría del presupuesto al final del año.

**Features clave:**
```
ratio_compras_fin_año > 0.6
es_fin_año_fiscal = 1
velocidad_compra > 4.0
distinct_categorias_30d alto
```

**Ejemplo:**
```
Ministerio X histórico:
- 2022: 65% de compras en nov-dic
- 2023: 70% de compras en nov-dic
- 2024: 68% de compras en nov-dic
→ Patrón sistemático de mala planificación
```

---

### Patrón 4: Compra Fuera de Perfil

**Definición**: Entidad comprando artículos no relacionados con su función.

**Features clave:**
```
ratio_articulo_entidad < 0.01
distinct_categorias_30d > percentil 95 de esa entidad
duracion_proceso_dias < 20
```

**Ejemplo:**
```
Hospital Regional compró:
- "Equipos de construcción pesada"
- Primera vez en 3 años comprando esta categoría
- Proveedor especializado en construcción, no salud
- Proceso de 15 días
```

---

### Patrón 5: Licitación Compleja Sospechosa

**Definición**: Licitación con demasiados ítems diversos, posiblemente diseñada para proveedor específico.

**Features clave:**
```
log_num_items_tender > 3.5 (30+ ítems)
concentracion_proveedor < 0.05
distinct_categorias_30d muy alto vs histórico
duracion_proceso_dias < 30
```

**Ejemplo:**
```
Licitación con 45 ítems de 8 categorías diferentes:
- Alimentos + Limpieza + Tecnología + Mobiliario + ...
- Solo un proveedor presentó oferta
- Proceso de 25 días (rápido para 45 ítems)
- Proveedor es "mayorista general" con poca especialización
```

---

## 📈 Importancia de Features (Estimada)

Basado en análisis de irregularidades en contratación pública:

| Rank | Feature | Poder Discriminativo | Uso Principal |
|------|---------|---------------------|---------------|
| 🥇 | `duracion_proceso_dias` | Alto | Detectar direccionamiento |
| 🥈 | `ratio_compras_fin_año` | Alto | Detectar apuro presupuestario |
| 🥉 | `distinct_categorias_30d` | Medio-Alto | Detectar compras fuera de perfil |
| 4 | `es_fin_año_fiscal` | Medio | Contexto temporal |
| 5 | `log_num_items_tender` | Medio | Detectar licitaciones complejas |

**Nota**: La importancia real depende del tipo de irregularidad prevalente en tu dataset.

---

## ⚙️ Configuración KNIME - Recordatorio

### Ventanas Móviles (distinct_categorias_30d)

```
Nodo: Moving Aggregation
⚠️ CONFIGURACIÓN CRÍTICA:
- Window Type: EVENT (no row-based)
- Event Column: dateCompra
- Window: 30 days BACKWARD
- Group by: buyerID
- Aggregation: Unique Count(descriptionClassification)
- ❌ Include current event: NO
```

### Ratio Fin de Año

```
IMPORTANTE: Necesita dos GroupBy separados
1. Total año (buyerID, year) → total_compras_año
2. Solo nov-dic (buyerID, year + filter month>=11) → compras_fin_año
3. Join ambos resultados
4. Math Formula: ratio = compras_fin_año / total_compras_año
```

---

## 🔍 Validación Específica Post-Detección

Para anomalías relacionadas con licitaciones, verificar:

### Checklist de Validación Manual

**Para Fragmentación:**
- [ ] ¿Múltiples compras del mismo artículo en corto período?
- [ ] ¿Montos justo debajo de límites legales?
- [ ] ¿Mismo proveedor o proveedores relacionados?
- [ ] ¿Existe justificación documentada de necesidad urgente?

**Para Direccionamiento:**
- [ ] ¿Especificaciones técnicas excesivamente específicas?
- [ ] ¿Solo un proveedor presentó oferta?
- [ ] ¿Proveedor tiene capacidad real de proveer?
- [ ] ¿Proceso cumplió plazos mínimos legales?

**Para Apuro Presupuestario:**
- [ ] ¿Patrón recurrente en años anteriores?
- [ ] ¿Artículos realmente necesarios o "justificatorios"?
- [ ] ¿Precios razonables o inflados por urgencia?
- [ ] ¿Hay planificación para próximo año?

**Para Compra Fuera de Perfil:**
- [ ] ¿Existe justificación técnica documentada?
- [ ] ¿Aprobación de autoridad superior?
- [ ] ¿Artículo relacionado indirectamente con función?
- [ ] ¿Primera vez o patrón emergente?

---

## 📚 Referencias Legales (Honduras)

### Límites para Compra Menor vs Licitación Pública

- **Compra Menor**: Hasta L. 50,000
- **Licitación Privada**: L. 50,001 - L. 500,000
- **Licitación Pública**: > L. 500,000

**Fragmentación ilegal**: Dividir compra de L. 600,000 en 12 compras de L. 50,000 para evitar licitación pública.

### Plazos Mínimos Legales

- **Compra Menor**: 5-10 días hábiles
- **Licitación Privada**: 15 días hábiles
- **Licitación Pública**: 30 días hábiles

**Direccionamiento sospechoso**: Completar licitación pública en 12 días.

---

## 🎓 Interpretación de Resultados

### Scoring de Riesgo

Después de Isolation Forest, puedes crear un "risk score" combinado:

```python
risk_score = 0
if duracion_proceso_dias < 15: risk_score += 3
if es_proveedor_nuevo == 1: risk_score += 2
if concentracion_proveedor < 0.05: risk_score += 2
if ratio_compras_fin_año > 0.5: risk_score += 2
if velocidad_compra > 3.0: risk_score += 3
if es_fin_año_fiscal == 1: risk_score += 1

# Clasificación
if risk_score >= 8: "🔴 Alto Riesgo - Revisar inmediatamente"
elif risk_score >= 5: "🟠 Riesgo Medio - Revisar pronto"
elif risk_score >= 3: "🟡 Riesgo Bajo - Monitorear"
else: "🟢 Normal"
```

---

## 💡 Recomendaciones de Uso

### 1. Combinar con Análisis de Red

Estas features se potencian cuando combinas con:
- **Análisis de red** entidad-proveedor
- **Clustering** de proveedores con patrones similares
- **Análisis temporal** de evolución de relaciones

### 2. Ajustar Umbrales por Sector

Diferentes tipos de entidades tienen patrones normales diferentes:

| Sector | ratio_compras_fin_año normal | distinct_categorias_30d normal |
|--------|------------------------------|-------------------------------|
| Hospitales | 0.25-0.35 | 3-6 |
| Municipalidades | 0.30-0.45 | 6-12 |
| Ministerios | 0.35-0.50 | 8-15 |

### 3. Monitoreo Continuo

Estas features son útiles para:
- **Análisis retrospectivo**: Detectar irregularidades pasadas
- **Monitoreo en tiempo real**: Alertas de comportamiento anómalo
- **Predicción**: Identificar entidades con riesgo de irregularidad futura

---

**Versión:** 1.0  
**Fecha:** Diciembre 2024  
**Autor:** Proyecto ONCAE_EDA  
**Contexto:** Licitaciones públicas Honduras 2022-2024


