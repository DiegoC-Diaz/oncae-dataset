# Guía de Agrupación de Licitaciones - Dataset ONCAE

## Estructura Jerárquica del Dataset

El dataset ONCAE sigue el estándar **OCDS (Open Contracting Data Standard)** y tiene una estructura jerárquica clara que permite agrupar las licitaciones de diferentes formas según el análisis que se desee realizar.

### Niveles de Agrupación (de Mayor a Menor)

```
1. ocidCompra (Nivel más alto - Proceso completo)
   └── 2. tenderID (Licitación)
       └── 3. awardsID (Adjudicación)
           └── 4. idCompra (Contrato)
               └── 5. itemID (Artículos/Items) ← Nivel más bajo (cada fila del dataset)
```

---

## Relaciones entre IDs

### 1. `ocidCompra` (Identificador Global)
- **Descripción**: OCID (Open Contracting ID) - Identificador único global del proceso de contratación según el estándar OCDS
- **Formato**: `ocds-{publicador}-{proceso}-{versión}`
- **Uso**: Clave primaria para relacionar todas las etapas del proceso (planning, tender, award, contract)
- **Relación**: 1 proceso → Múltiples licitaciones, adjudicaciones y contratos

### 2. `tenderID` (Licitación)
- **Descripción**: Identificador único de la licitación (tender). La licitación es la etapa donde se publica la convocatoria y se reciben ofertas de los proveedores
- **Etapa OCDS**: Tender
- **Uso**: Identificar y agrupar registros relacionados a la misma licitación
- **Relación**: 1 licitación → Múltiples items/artículos

### 3. `awardsID` (Adjudicación)
- **Descripción**: Identificador único de la adjudicación (award). La adjudicación es la etapa donde se selecciona al proveedor ganador de la licitación
- **Etapa OCDS**: Award
- **Relación**: Una licitación (tender) puede tener múltiples adjudicaciones
- **Uso**: Identificar adjudicaciones específicas y relacionarlas con proveedores

### 4. `idCompra` (Contrato)
- **Descripción**: Identificador interno del proceso de compra/contratación en el sistema HonduCompras
- **Etapa OCDS**: Contract
- **Relación**: Un contrato puede tener múltiples artículos/items
- **Uso**: Identificador secundario para referencias internas

### 5. `itemID` (Artículo/Item)
- **Descripción**: Identificador único del artículo/item dentro del contrato
- **Etapa OCDS**: Item (presente en Tender, Award, Contract)
- **Relación**: Cada fila del dataset representa un item único
- **Uso**: Identificar artículos específicos dentro de una licitación o contrato

---

## IDs Relacionados con Entidades

### `buyerID` (Comprador)
- **Descripción**: Identificador único de la entidad compradora (buyer) - organización gubernamental que realiza la compra
- **Valores únicos**: 126 entidades diferentes en el dataset
- **Relación**: `buyerID` → Múltiples `tenderID` (una entidad puede tener múltiples licitaciones)
- **Uso**: Agrupar y analizar gastos por entidad compradora

### `idUnidadBuyer` (Unidad del Comprador)
- **Descripción**: Identificador de la unidad u oficina específica dentro de la entidad compradora
- **Valores únicos**: 358 unidades diferentes
- **Jerarquía**: `buyerID` → `idUnidadBuyer` (una entidad puede tener múltiples unidades)
- **Uso**: Análisis granular de gastos a nivel de unidad/oficina

### `idSupplier` (Proveedor)
- **Descripción**: Identificador único del proveedor/contratista. En Honduras, generalmente formato `HN-RTN-{número}`
- **Valores únicos**: 3,787 proveedores diferentes
- **Relación**: `idSupplier` → Múltiples `awardsID` → Múltiples `tenderID`
- **Uso**: Agrupar contratos por proveedor, análisis de concentración de proveedores

---

## Cómo Agrupar Licitaciones

### Ejemplos de Agrupación con Python/Pandas

#### 1. Agrupar por LICITACIÓN (tenderID)
```python
import pandas as pd

# Cargar datos
df = pd.read_csv('data/licitaciones_2024_oncae.csv', encoding='latin-1')

# Agrupar por licitación
licitaciones = df.groupby('tenderID')

# Obtener estadísticas por licitación
stats_licitacion = df.groupby('tenderID').agg({
    'itemID': 'count',  # Número de items por licitación
    'quantityItem': 'sum',  # Cantidad total de items
    'buyerID': 'first',  # Comprador (debe ser el mismo para todos los items)
    'idSupplier': 'first'  # Proveedor (debe ser el mismo para todos los items)
}).rename(columns={'itemID': 'num_items'})

print(stats_licitacion.head())
```

#### 2. Agrupar por COMPRADOR (buyerID)
```python
# Agrupar por comprador
compras_por_entidad = df.groupby('buyerID')

# Estadísticas por entidad compradora
stats_comprador = df.groupby('buyerID').agg({
    'tenderID': 'nunique',  # Número de licitaciones únicas
    'itemID': 'count',  # Total de items comprados
    'quantityItem': 'sum'  # Cantidad total
}).rename(columns={
    'tenderID': 'num_licitaciones',
    'itemID': 'total_items'
})

print(stats_comprador.head())
```

#### 3. Agrupar por PROCESO COMPLETO (ocidCompra)
```python
# Agrupar por proceso completo
procesos = df.groupby('ocidCompra')

# Estadísticas por proceso
stats_proceso = df.groupby('ocidCompra').agg({
    'tenderID': 'nunique',
    'awardsID': 'nunique',
    'itemID': 'count',
    'buyerID': 'first',
    'idSupplier': 'first'
})
```

#### 4. Agrupar por PROVEEDOR (idSupplier)
```python
# Agrupar por proveedor
compras_por_proveedor = df.groupby('idSupplier')

# Estadísticas por proveedor
stats_proveedor = df.groupby('idSupplier').agg({
    'tenderID': 'nunique',  # Número de licitaciones ganadas
    'itemID': 'count',  # Total de items suministrados
    'buyerID': 'nunique'  # Número de compradores diferentes
}).rename(columns={
    'tenderID': 'licitaciones_ganadas',
    'itemID': 'total_items',
    'buyerID': 'num_compradores'
})
```

#### 5. Agrupar por LICITACIÓN Y PROVEEDOR
```python
# Agrupar por licitación y proveedor
licitacion_proveedor = df.groupby(['tenderID', 'idSupplier'])

# Estadísticas combinadas
stats_combinado = df.groupby(['tenderID', 'idSupplier']).agg({
    'itemID': 'count',
    'quantityItem': 'sum',
    'buyerID': 'first'
})
```

#### 6. Agrupar por COMPRADOR Y LICITACIÓN
```python
# Agrupar por comprador y licitación
comprador_licitacion = df.groupby(['buyerID', 'tenderID'])

# Estadísticas por comprador-licitación
stats_comprador_licitacion = df.groupby(['buyerID', 'tenderID']).agg({
    'itemID': 'count',
    'quantityItem': 'sum',
    'idSupplier': 'first',
    'tenderStartDate': 'first',
    'tenderEndDate': 'first'
})
```

#### 7. Agrupar por UNIDAD COMPRADORA
```python
# Agrupar por unidad compradora
compras_por_unidad = df.groupby('idUnidadBuyer')

# Estadísticas por unidad
stats_unidad = df.groupby('idUnidadBuyer').agg({
    'tenderID': 'nunique',
    'itemID': 'count',
    'buyerID': 'first',  # Entidad padre
    'nameUnidadBuyer': 'first'
})
```

---

## Estructura del Dataset

### Características Importantes

- **Cada fila del dataset representa un ITEM (artículo)**
- Un mismo `tenderID` puede aparecer en múltiples filas (una por cada item)
- Un mismo `buyerID` puede aparecer en múltiples filas (una entidad puede tener múltiples licitaciones)
- Un mismo `idSupplier` puede aparecer en múltiples filas (un proveedor puede ganar múltiples licitaciones)

### Ejemplo Práctico de Estructura

```
Licitación ABC-123 (tenderID)
├── Comprador: Secretaría de Salud (buyerID: SESAL-001)
│   └── Unidad: Hospital Nacional (idUnidadBuyer: HOSP-001)
├── Items:
│   ├── Item 1: Medicamentos (itemID: ITEM-001)
│   ├── Item 2: Equipos médicos (itemID: ITEM-002)
│   └── Item 3: Servicios de limpieza (itemID: ITEM-003)
├── Adjudicación: AWARD-456 (awardsID)
├── Proveedor: Farmacia XYZ (idSupplier: HN-RTN-12345)
└── Proceso: ocds-123456-001-001 (ocidCompra)
```

**En el dataset, esto aparecería como 3 filas:**
- Fila 1: tenderID=ABC-123, itemID=ITEM-001, buyerID=SESAL-001, ...
- Fila 2: tenderID=ABC-123, itemID=ITEM-002, buyerID=SESAL-001, ...
- Fila 3: tenderID=ABC-123, itemID=ITEM-003, buyerID=SESAL-001, ...

---

## Resumen de Relaciones

| ID | Nivel | Agrupa | Relación | Uso Principal |
|---|---|---|---|---|
| `ocidCompra` | Proceso | Todo el proceso completo | 1:N con tenderID | Análisis de procesos completos |
| `tenderID` | Licitación | Licitación específica | 1:N con itemID | Análisis por licitación |
| `awardsID` | Adjudicación | Adjudicación específica | 1:N con itemID | Análisis de adjudicaciones |
| `buyerID` | Entidad | Entidad compradora | 1:N con tenderID | Análisis por comprador |
| `idUnidadBuyer` | Unidad | Unidad dentro de entidad | 1:N con tenderID | Análisis granular |
| `idSupplier` | Proveedor | Proveedor/contratista | 1:N con awardsID | Análisis por proveedor |
| `itemID` | Item | Artículo individual | 1:1 (cada fila) | Identificación de items |

---

## Casos de Uso Comunes

### 1. Contar Items por Licitación
```python
items_por_licitacion = df.groupby('tenderID')['itemID'].count()
```

### 2. Encontrar Licitaciones con Más Items
```python
licitaciones_mas_items = df.groupby('tenderID')['itemID'].count().sort_values(ascending=False)
```

### 3. Analizar Compras por Entidad
```python
compras_entidad = df.groupby('buyerID').agg({
    'tenderID': 'nunique',
    'itemID': 'count'
})
```

### 4. Identificar Proveedores Más Activos
```python
proveedores_activos = df.groupby('idSupplier')['tenderID'].nunique().sort_values(ascending=False)
```

### 5. Análisis de Concentración (Proveedores por Comprador)
```python
concentracion = df.groupby(['buyerID', 'idSupplier']).size().reset_index(name='num_contratos')
```

---

## Procesamiento de Texto (NLP) - Tips y Sugerencias

### Columnas con Texto en el Dataset

El dataset contiene varias columnas con información textual que pueden beneficiarse del procesamiento de lenguaje natural:

1. **`descriptionItem`**: Descripción del artículo en la licitación
2. **`descriptionItemCompra`**: Descripción del artículo en el contrato
3. **`descriptionClassification`**: Descripción de la clasificación del producto/servicio
4. **`nameBuyer`**: Nombre de la entidad compradora
5. **`nameUnidadBuyer`**: Nombre de la unidad compradora
6. **`nameSupplier`**: Nombre del proveedor
7. **`nameProcuringEntity`**: Nombre de la entidad que gestiona el proceso

### 1. Limpieza y Normalización de Texto

#### Eliminar Caracteres Especiales y Normalizar
```python
import re
import unicodedata

def limpiar_texto(texto):
    """
    Limpia y normaliza texto eliminando caracteres especiales
    y normalizando acentos
    """
    if pd.isna(texto):
        return ""
    
    # Convertir a string
    texto = str(texto)
    
    # Normalizar caracteres Unicode (NFD -> NFC)
    texto = unicodedata.normalize('NFD', texto)
    
    # Eliminar caracteres de control
    texto = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', texto)
    
    # Eliminar espacios múltiples
    texto = re.sub(r'\s+', ' ', texto)
    
    # Eliminar espacios al inicio y final
    texto = texto.strip()
    
    return texto

# Aplicar a columnas de texto
df['descriptionItem_clean'] = df['descriptionItem'].apply(limpiar_texto)
df['nameSupplier_clean'] = df['nameSupplier'].apply(limpiar_texto)
```

#### Normalizar Nombres de Proveedores
```python
def normalizar_nombre_proveedor(nombre):
    """
    Normaliza nombres de proveedores eliminando variaciones comunes
    """
    if pd.isna(nombre):
        return ""
    
    nombre = str(nombre).upper()
    
    # Eliminar sufijos comunes
    nombre = re.sub(r'\s*S\.\s*DE\s*R\.\s*L\.', '', nombre)
    nombre = re.sub(r'\s*S\.\s*A\.', '', nombre)
    nombre = re.sub(r'\s*COMPRA\s*MENOR', '', nombre)
    nombre = re.sub(r'\*+', '', nombre)
    
    # Normalizar espacios
    nombre = re.sub(r'\s+', ' ', nombre).strip()
    
    return nombre

df['nameSupplier_normalized'] = df['nameSupplier'].apply(normalizar_nombre_proveedor)
```

### 2. Análisis de Similitud de Texto

#### Detectar Proveedores Duplicados por Similitud
```python
from difflib import SequenceMatcher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def similitud_texto(texto1, texto2):
    """Calcula similitud entre dos textos"""
    if pd.isna(texto1) or pd.isna(texto2):
        return 0.0
    return SequenceMatcher(None, str(texto1).lower(), str(texto2).lower()).ratio()

# Ejemplo: Encontrar proveedores con nombres similares
proveedores_unicos = df['nameSupplier_normalized'].unique()
matriz_similitud = []

for i, prov1 in enumerate(proveedores_unicos[:100]):  # Limitar para ejemplo
    for j, prov2 in enumerate(proveedores_unicos[i+1:100]):
        sim = similitud_texto(prov1, prov2)
        if sim > 0.85:  # Umbral de similitud
            matriz_similitud.append({
                'proveedor1': prov1,
                'proveedor2': prov2,
                'similitud': sim
            })

duplicados_potenciales = pd.DataFrame(matriz_similitud)
```

#### Usar TF-IDF para Comparar Descripciones
```python
# Vectorizar descripciones de items
vectorizer = TfidfVectorizer(
    max_features=1000,
    stop_words='spanish',  # Si tienes stop words en español
    ngram_range=(1, 2),
    min_df=2
)

descripciones = df['descriptionItem_clean'].fillna('')
tfidf_matrix = vectorizer.fit_transform(descripciones)

# Encontrar items similares
similarity_matrix = cosine_similarity(tfidf_matrix)
```

### 3. Extracción de Información

#### Extraer Categorías de Productos
```python
import re

def extraer_categoria(descripcion):
    """
    Extrae categorías comunes de productos desde la descripción
    """
    if pd.isna(descripcion):
        return "DESCONOCIDO"
    
    descripcion = str(descripcion).upper()
    
    categorias = {
        'MEDICAMENTOS': r'MEDICAMENTO|FARMACO|MEDICINA|PASTILLA|COMPRIMIDO',
        'EQUIPOS_MEDICOS': r'EQUIPO|INSTRUMENTO|DISPOSITIVO|APARATO',
        'SERVICIOS': r'SERVICIO|CONSULTORIA|ASESORIA|MANTENIMIENTO',
        'ALIMENTOS': r'ALIMENTO|COMIDA|PRODUCTO\s*ALIMENTICIO',
        'MATERIALES': r'MATERIAL|SUMINISTRO|INSUMO',
        'TECNOLOGIA': r'COMPUTADORA|LAPTOP|SOFTWARE|SISTEMA|TECNOLOGIA',
        'VEHICULOS': r'VEHICULO|AUTOMOVIL|MOTOCICLETA|TRANSPORTE',
        'CONSTRUCCION': r'CONSTRUCCION|OBRA|EDIFICIO|MATERIAL\s*DE\s*CONSTRUCCION'
    }
    
    for categoria, patron in categorias.items():
        if re.search(patron, descripcion):
            return categoria
    
    return "OTROS"

df['categoria_producto'] = df['descriptionItem'].apply(extraer_categoria)
```

#### Extraer Unidades de Medida
```python
def extraer_unidad_medida(descripcion):
    """
    Extrae unidades de medida mencionadas en la descripción
    """
    if pd.isna(descripcion):
        return None
    
    unidades = {
        'KILOGRAMO': r'KG|KILOGRAMO|KILO',
        'LITRO': r'L|LITRO',
        'METRO': r'M|METRO',
        'UNIDAD': r'UNIDAD|PIEZA|UN',
        'CAJA': r'CAJA|BOX',
        'PAQUETE': r'PAQUETE|PKG'
    }
    
    descripcion = str(descripcion).upper()
    for unidad, patron in unidades.items():
        if re.search(patron, descripcion):
            return unidad
    
    return None

df['unidad_extraida'] = df['descriptionItem'].apply(extraer_unidad_medida)
```

### 4. Análisis de Sentimiento y Clasificación

#### Clasificar Descripciones por Tipo
```python
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import train_test_split

# Preparar datos para clasificación
# Ejemplo: Clasificar items como "PRODUCTO" o "SERVICIO"
def etiquetar_tipo(descripcion):
    """Etiqueta manual simple para entrenamiento"""
    descripcion = str(descripcion).upper()
    if any(palabra in descripcion for palabra in ['SERVICIO', 'CONSULTORIA', 'ASESORIA', 'MANTENIMIENTO']):
        return 'SERVICIO'
    return 'PRODUCTO'

# Crear etiquetas
df['tipo_item'] = df['descriptionItem'].apply(etiquetar_tipo)

# Vectorizar y entrenar modelo (ejemplo)
vectorizer = CountVectorizer(max_features=500, stop_words='spanish')
X = vectorizer.fit_transform(df['descriptionItem_clean'].fillna(''))
y = df['tipo_item']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
clf = MultinomialNB()
clf.fit(X_train, y_train)
```

### 5. Agrupación de Textos Similares

#### Agrupar Descripciones Similares
```python
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

# Reducir dimensionalidad para clustering
pca = PCA(n_components=50)
X_reduced = pca.fit_transform(tfidf_matrix.toarray())

# Clustering K-means
n_clusters = 20  # Ajustar según necesidad
kmeans = KMeans(n_clusters=n_clusters, random_state=42)
df['cluster_descripcion'] = kmeans.fit_predict(X_reduced)

# Analizar clusters
for i in range(n_clusters):
    cluster_items = df[df['cluster_descripcion'] == i]['descriptionItem'].head(5)
    print(f"\nCluster {i}:")
    print(cluster_items.tolist())
```

### 6. Análisis de Frecuencia y Términos

#### Términos Más Frecuentes
```python
from collections import Counter
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize

# Descargar recursos de NLTK (solo primera vez)
# nltk.download('punkt')
# nltk.download('stopwords')

# Obtener stop words en español
try:
    stop_words_es = set(stopwords.words('spanish'))
except:
    stop_words_es = set(['el', 'la', 'de', 'y', 'a', 'en', 'un', 'una', 'es', 'son'])

def obtener_terminos_frecuentes(textos, top_n=20):
    """
    Obtiene los términos más frecuentes de una serie de textos
    """
    all_words = []
    for texto in textos:
        if pd.notna(texto):
            palabras = word_tokenize(str(texto).lower())
            palabras = [p for p in palabras if p.isalpha() and p not in stop_words_es]
            all_words.extend(palabras)
    
    return Counter(all_words).most_common(top_n)

# Términos más frecuentes en descripciones de items
terminos_items = obtener_terminos_frecuentes(df['descriptionItem'], top_n=30)
print("Términos más frecuentes en descripciones:")
for termino, frecuencia in terminos_items:
    print(f"  {termino}: {frecuencia}")
```

### 7. Detección de Duplicados y Variaciones

#### Detectar Variaciones de Nombres
```python
from rapidfuzz import fuzz, process

def encontrar_duplicados_por_similitud(serie, umbral=85):
    """
    Encuentra valores duplicados por similitud de texto
    """
    valores_unicos = serie.dropna().unique()
    duplicados = []
    
    for i, valor1 in enumerate(valores_unicos):
        for valor2 in valores_unicos[i+1:]:
            similitud = fuzz.ratio(str(valor1), str(valor2))
            if similitud >= umbral:
                duplicados.append({
                    'valor1': valor1,
                    'valor2': valor2,
                    'similitud': similitud
                })
    
    return pd.DataFrame(duplicados)

# Encontrar proveedores con nombres similares
duplicados_proveedores = encontrar_duplicados_por_similitud(
    df['nameSupplier'], 
    umbral=90
)
```

### 8. Normalización de Entidades

#### Normalizar Nombres de Entidades Gubernamentales
```python
def normalizar_entidad(nombre):
    """
    Normaliza nombres de entidades gubernamentales
    """
    if pd.isna(nombre):
        return ""
    
    nombre = str(nombre).upper()
    
    # Abreviaciones comunes
    reemplazos = {
        'SECRETARIA': 'SECRETARÍA',
        'SECRETARIA DE ESTADO': 'S.E.',
        'MUNICIPALIDAD': 'MUN.',
        'ALCALDIA': 'ALCALDÍA',
        'INSTITUTO': 'INST.',
        'HONDURAS': 'HN',
        'HONDUREÑO': 'HN'
    }
    
    for original, reemplazo in reemplazos.items():
        nombre = nombre.replace(original, reemplazo)
    
    # Eliminar espacios múltiples
    nombre = re.sub(r'\s+', ' ', nombre).strip()
    
    return nombre

df['nameBuyer_normalized'] = df['nameBuyer'].apply(normalizar_entidad)
```

### 9. Extracción de Números y Cantidades

#### Extraer Cantidades Mencionadas en Texto
```python
def extraer_cantidades_texto(texto):
    """
    Extrae números y cantidades mencionadas en el texto
    """
    if pd.isna(texto):
        return []
    
    # Buscar patrones numéricos
    patrones = [
        r'\d+',  # Números simples
        r'\d+\.\d+',  # Decimales
        r'\d+\s*(?:mil|millones?|m)',  # Con palabras
    ]
    
    cantidades = []
    for patron in patrones:
        matches = re.findall(patron, str(texto), re.IGNORECASE)
        cantidades.extend(matches)
    
    return cantidades

df['cantidades_extraidas'] = df['descriptionItem'].apply(extraer_cantidades_texto)
```

### 10. Mejores Prácticas para NLP en este Dataset

#### Checklist de Preprocesamiento
- [ ] **Normalizar encoding**: Asegurar UTF-8 o Latin-1
- [ ] **Eliminar caracteres especiales**: Limpiar caracteres de control
- [ ] **Normalizar espacios**: Eliminar espacios múltiples
- [ ] **Manejar valores nulos**: Reemplazar NaN con strings vacíos
- [ ] **Case normalization**: Decidir si usar mayúsculas o minúsculas
- [ ] **Eliminar stop words**: Usar stop words en español
- [ ] **Stemming/Lemmatización**: Considerar para español (ej: NLTK, spaCy)

#### Librerías Recomendadas
```python
# Procesamiento básico
import re
import unicodedata
import pandas as pd

# NLP avanzado
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import SnowballStemmer

# Similitud de texto
from difflib import SequenceMatcher
from rapidfuzz import fuzz, process
from sklearn.metrics.pairwise import cosine_similarity

# Vectorización
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer

# Clustering y clasificación
from sklearn.cluster import KMeans
from sklearn.naive_bayes import MultinomialNB

# Procesamiento en español (alternativa más robusta)
# import spacy
# nlp = spacy.load('es_core_news_sm')
```

#### Consideraciones Especiales
1. **Idioma**: El dataset está en español, usar herramientas compatibles
2. **Abreviaciones**: Muchos nombres tienen abreviaciones (S.E., MUN., etc.)
3. **Variaciones**: Los mismos proveedores pueden aparecer con nombres ligeramente diferentes
4. **Formato inconsistente**: Los textos pueden tener diferentes formatos y estilos
5. **Términos técnicos**: Muchos términos específicos del dominio de compras públicas

---

## Referencias

- [Estándar OCDS](https://standard.open-contracting.org/)
- [Documentación ONCAE](oncae_doc.txt)
- Dataset: `data/licitaciones_2024_oncae.csv`
- Diccionario de Columnas: `diccionario_columnas.md`

---

## Notas Finales

- El dataset tiene **46,064 filas** (una por cada item)
- Cada fila representa un **item individual** dentro de una licitación
- Para analizar a nivel de licitación, es necesario **agrupar por `tenderID`**
- Para analizar a nivel de comprador, agrupar por **`buyerID`**
- Para análisis de proveedores, agrupar por **`idSupplier`**

---

*Documento generado para el proyecto ONCAE_EDA*
*Última actualización: 2024*

