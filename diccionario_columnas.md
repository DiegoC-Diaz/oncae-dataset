# Diccionario de Columnas - Dataset ONCAE 2024
## Estándar OCDS (Open Contracting Data Standard)

Este documento describe todas las columnas del dataset de licitaciones públicas de Honduras publicado por ONCAE.

---

## Identificadores del Proceso de Contratación

### `ocidCompra`
- **Tipo**: String (object)
- **Descripción**: OCID (Open Contracting ID) - Identificador único global del proceso de contratación según el estándar OCDS. Formato: `ocds-{publicador}-{proceso}-{versión}`
- **Ejemplo**: `ocds-123456-001-001`
- **Uso**: Clave primaria para relacionar todas las etapas del proceso (planning, tender, award, contract)

### `idCompra`
- **Tipo**: String (object)
- **Descripción**: Identificador interno del proceso de compra/contratación en el sistema HonduCompras
- **Uso**: Identificador secundario para referencias internas

---

## Etapa: Tender (Licitación)

### `tenderID`
- **Tipo**: String (object)
- **Descripción**: Identificador único de la licitación (tender). La licitación es la etapa donde se publica la convocatoria y se reciben ofertas de los proveedores
- **Etapa OCDS**: Tender
- **Uso**: Identificar y agrupar registros relacionados a la misma licitación

### `tenderStatus`
- **Tipo**: String (object)
- **Descripción**: Estado actual de la licitación. Valores posibles: `complete` (completada), `cancelled` (cancelada), `unsuccessful` (fallida), etc.
- **Valores en dataset**: Todos los registros tienen valor `complete`
- **Uso**: Filtrar licitaciones por estado

### `tenderStartDate`
- **Tipo**: String (datetime ISO 8601)
- **Descripción**: Fecha y hora de inicio del proceso de licitación (publicación de la convocatoria)
- **Formato**: ISO 8601 con zona horaria (ej: `2024-01-15T08:00:00-06:00`)
- **Uso**: Análisis temporal, calcular duración de licitaciones

### `tenderEndDate`
- **Tipo**: String (datetime ISO 8601)
- **Descripción**: Fecha y hora de cierre del proceso de licitación (último momento para recibir ofertas)
- **Formato**: ISO 8601 con zona horaria
- **Uso**: Análisis temporal, calcular duración de licitaciones

### `enquiryStartDate`
- **Tipo**: String (datetime ISO 8601)
- **Descripción**: Fecha de inicio del período de consultas/preparación, donde los proveedores pueden hacer preguntas sobre la licitación
- **Formato**: ISO 8601 con zona horaria
- **Uso**: Análisis del proceso de preparación

### `enquiryEndDate`
- **Tipo**: String (datetime ISO 8601)
- **Descripción**: Fecha de fin del período de consultas/preparación
- **Formato**: ISO 8601 con zona horaria
- **Uso**: Análisis del proceso de preparación

### `procurementMethod`
- **Tipo**: String (object)
- **Descripción**: Método de contratación utilizado. Valores comunes: `open` (abierto), `selective` (selectivo), `limited` (limitado), `direct` (directo)
- **Valores en dataset**: Todos los registros tienen valor `open` (licitación abierta)
- **Uso**: Clasificar procesos por tipo de método

### `procurementMethodDetails`
- **Tipo**: String (object)
- **Descripción**: Detalles específicos del método de contratación según la normativa hondureña
- **Valores en dataset**: Todos los registros tienen valor `Compra Menor`
- **Uso**: Clasificación más detallada del tipo de compra

---

## Etapa: Award (Adjudicación)

### `awardsID`
- **Tipo**: String (object)
- **Descripción**: Identificador único de la adjudicación (award). La adjudicación es la etapa donde se selecciona al proveedor ganador de la licitación
- **Etapa OCDS**: Award
- **Relación**: Una licitación (tender) puede tener múltiples adjudicaciones
- **Uso**: Identificar adjudicaciones específicas

---

## Etapa: Contract (Contrato)

### `dateCompra`
- **Tipo**: String (datetime ISO 8601)
- **Descripción**: Fecha y hora de la compra/contrato. Representa cuando se formalizó el contrato con el proveedor
- **Formato**: ISO 8601 con zona horaria
- **Etapa OCDS**: Contract
- **Uso**: Análisis temporal de contratos, identificar tendencias mensuales/anuales

---

## Información del Comprador (Buyer)

### `buyerID`
- **Tipo**: String (object)
- **Descripción**: Identificador único de la entidad compradora (buyer) - organización gubernamental que realiza la compra
- **Valores únicos**: 126 entidades diferentes
- **Uso**: Agrupar y analizar gastos por entidad compradora

### `nameBuyer`
- **Tipo**: String (object)
- **Descripción**: Nombre completo de la entidad compradora (organización gubernamental)
- **Ejemplos**: "Secretaria de Estado en el Despacho de Salud Pública (SESAL)", "Municipalidad de El Progreso, Yoro"
- **Uso**: Identificación legible de compradores, análisis de gasto por entidad

### `idUnidadBuyer`
- **Tipo**: String (object)
- **Descripción**: Identificador de la unidad u oficina específica dentro de la entidad compradora que realiza la compra. Usa la extensión `memberOf` de OCDS para representar jerarquías organizacionales
- **Valores únicos**: 358 unidades diferentes
- **Formato**: Generalmente `{idUnidad}-{idEntidad}` (ej: `PLeQ0L-yRlxYR`)
- **Uso**: Análisis granular de gastos a nivel de unidad/oficina

### `nameUnidadBuyer`
- **Tipo**: String (object)
- **Descripción**: Nombre de la unidad u oficina específica dentro de la entidad compradora
- **Ejemplos**: "Unidad Central", "Alcaldía Municipal de El Progreso", "Gerencia Administrativa"
- **Nota**: El nombre "Unidad Central" es muy común (31.26% de los registros) y se usa por múltiples entidades
- **Uso**: Identificación de unidades específicas, análisis de gasto por unidad

### `nameProcuringEntity`
- **Tipo**: String (object)
- **Descripción**: Nombre de la entidad que gestiona el proceso de contratación (puede ser diferente del comprador final)
- **Uso**: Identificar entidades que gestionan procesos de contratación

---

## Información del Proveedor (Supplier)

### `idSupplier`
- **Tipo**: String (object)
- **Descripción**: Identificador único del proveedor/contratista. En Honduras, generalmente usa el formato `HN-RTN-{número}` donde RTN es el Registro Tributario Nacional
- **Valores únicos**: 3,787 proveedores diferentes
- **Uso**: Agrupar contratos por proveedor, análisis de concentración de proveedores

### `nameSupplier`
- **Tipo**: String (object)
- **Descripción**: Nombre completo o razón social del proveedor/contratista
- **Valores únicos**: 4,512 nombres diferentes (puede haber variaciones del mismo proveedor)
- **Ejemplos**: "PAPELERIA HONDURAS, S. DE R. L.", "DISTRIBUIDORA DE PRODUCTOS Y SERVICIOS PIZZATI*COMPRA MENOR"
- **Nota**: Puede haber duplicados por diferencias en formato, abreviaciones o errores de tipeo
- **Uso**: Identificación legible de proveedores, análisis de proveedores más frecuentes

---

## Información de Items/Artículos

### `itemID`
- **Tipo**: String (object)
- **Descripción**: Identificador único del artículo/item dentro del contrato. Cada contrato puede tener múltiples artículos
- **Valores únicos**: 46,064 (un ID por cada registro/fila)
- **Uso**: Identificar artículos específicos

### `descriptionItem`
- **Tipo**: String (object)
- **Descripción**: Descripción detallada del artículo/item que se está comprando en la licitación
- **Valores únicos**: 44,669 descripciones diferentes
- **Uso**: Análisis de tipos de productos/servicios más comprados

### `descriptionItemCompra`
- **Tipo**: String (object)
- **Descripción**: Descripción del artículo/item en el momento de la compra/contrato (puede diferir de la descripción en la licitación)
- **Valores únicos**: 44,649 descripciones diferentes
- **Uso**: Comparar descripciones entre licitación y contrato

### `quantityItem`
- **Tipo**: Integer (int64)
- **Descripción**: Cantidad del artículo/item especificada en la licitación
- **Estadísticas**: 
  - Media: 131.05 unidades
  - Mediana: 1 unidad
  - Máximo: 322,580 unidades
- **Uso**: Análisis de volúmenes de compra

### `itemQuantityCompra`
- **Tipo**: Integer (int64)
- **Descripción**: Cantidad del artículo/item en el momento de la compra/contrato (puede diferir de la cantidad en la licitación)
- **Uso**: Comparar cantidades entre licitación y contrato, análisis de modificaciones

### `unitItem`
- **Tipo**: String (object)
- **Descripción**: Unidad de medida del artículo/item (ej: "unidad", "kilogramo", "litro", "servicio")
- **Valores únicos**: 65 unidades diferentes
- **Uso**: Normalización de cantidades, análisis por tipo de unidad

### `priceItemCompra`
- **Tipo**: Float (float64)
- **Descripción**: Precio unitario del artículo/item en el momento de la compra/contrato
- **⚠️ PROBLEMA DE CALIDAD**: Esta columna tiene 100% de valores faltantes (46,064 nulos)
- **Uso**: Análisis de precios, cálculo de valores totales (NO DISPONIBLE actualmente)

---

## Clasificación de Productos/Servicios

### `classificationID`
- **Tipo**: Integer (int64)
- **Descripción**: Identificador numérico de la clasificación del producto/servicio según el esquema de clasificación
- **Rango**: 501,015 a 98,101,630
- **Uso**: Agrupar compras por tipo de producto/servicio

### `schemeClassification`
- **Tipo**: String (object)
- **Descripción**: Esquema o estándar de clasificación utilizado. Valores comunes: `UNSPSC` (United Nations Standard Products and Services Code), `CPV` (Common Procurement Vocabulary)
- **Valores en dataset**: Todos los registros usan `UNSPSC`
- **Uso**: Identificar el estándar de clasificación

### `descriptionClassification`
- **Tipo**: String (object)
- **Descripción**: Descripción textual de la categoría de clasificación del producto/servicio según el esquema utilizado
- **Uso**: Identificación legible de categorías de productos/servicios

---

## Notas Importantes

### Relaciones entre Etapas OCDS:
1. **Un OCID** puede tener **múltiples releases** (versiones del proceso)
2. **Una licitación (tender)** puede resultar en **múltiples adjudicaciones (awards)**
3. **Múltiples adjudicaciones** pueden resultar en **múltiples contratos (contracts)**
4. **Un contrato** puede tener **múltiples artículos/items**

### Jerarquía de Organizaciones:
- En Honduras se usa la extensión `memberOf` de OCDS para representar que las unidades compradoras (`idUnidadBuyer`) pertenecen a entidades padre (`buyerID`)
- Esto permite análisis tanto a nivel de entidad como a nivel de unidad/oficina

### Problemas de Calidad de Datos Identificados:
- ⚠️ `priceItemCompra`: 100% de valores faltantes - **NO USAR para análisis de valores**
- ⚠️ `nameSupplier`: Puede haber duplicados por variaciones en formato (usar `idSupplier` para agrupar)

---

## Referencias
- [Estándar OCDS](https://standard.open-contracting.org/)
- [Documentación ONCAE](oncae_doc.txt)
- Dataset: `data/licitaciones_2024_oncae.csv`

