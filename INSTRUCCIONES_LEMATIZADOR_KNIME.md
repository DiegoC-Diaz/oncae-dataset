# Instrucciones para Usar el Lematizador en Español en KNIME

## Requisitos Previos

### 1. Instalar la Extensión de Python en KNIME

1. Abre KNIME Analytics Platform
2. Ve a `File` → `Install KNIME Extensions...`
3. Busca "KNIME Python Integration" o "KNIME Python Scripting"
4. Instala la extensión
5. Reinicia KNIME si es necesario

### 2. Configurar el Entorno de Python

1. Ve a `File` → `Preferences` → `KNIME` → `Python`
2. Configura la ruta a tu instalación de Python
3. **Recomendado**: Usa Conda para gestionar entornos aislados

### 3. Instalar spaCy y el Modelo en Español

Abre una terminal/consola y ejecuta:

```bash
# Instalar spaCy
pip install spacy

# Descargar el modelo en español (modelo pequeño - recomendado para empezar)
python -m spacy download es_core_news_sm

# OPCIONAL: Modelo mediano (más preciso, más lento)
python -m spacy download es_core_news_md

# OPCIONAL: Modelo grande (más preciso, más lento, más espacio)
python -m spacy download es_core_news_lg
```

**Nota**: El modelo pequeño (`es_core_news_sm`) es suficiente para la mayoría de casos y es más rápido.

## Uso en KNIME

### Paso 1: Preparar los Datos

1. Carga tu dataset usando un nodo `File Reader` o `CSV Reader`
2. Si tienes texto en formato string, puedes convertirlo a Document usando:
   - Nodo `Strings to Document` (de la extensión Text Processing)

### Paso 2: Agregar el Nodo Python Script

1. En tu workflow, arrastra un nodo `Python Script` desde la paleta
2. Conecta la salida de tu nodo anterior al nodo Python Script

### Paso 3: Configurar el Script

1. Haz doble clic en el nodo `Python Script`
2. En la pestaña "Script", copia y pega el contenido de `lematizador_espanol_knime_simple.py`
3. O si prefieres más opciones, usa `lematizador_espanol_knime.py`

### Paso 4: Configurar el Entorno de Python

1. En la configuración del nodo Python Script, ve a la pestaña "Flow Variables"
2. Asegúrate de que el entorno de Python esté configurado correctamente
3. Si usas Conda, puedes usar el nodo `Conda Environment Propagation` antes del Python Script

### Paso 5: Ejecutar

1. Haz clic derecho en el nodo → `Execute`
2. El script procesará automáticamente la columna de texto
3. La salida incluirá una nueva columna llamada `texto_lematizado`

## Detección Automática de Columnas

El script detecta automáticamente la columna de texto buscando estos nombres:
- `Document` (formato de documento de KNIME)
- `document`
- `texto`
- `text`
- `descriptionItem`
- `descriptionItemCompra`
- `nameSupplier`
- `nameBuyer`

Si ninguna de estas columnas existe, usará la primera columna de tipo string/object.

## Ejemplo de Workflow

```
[CSV Reader] 
    ↓
[Strings to Document] (opcional, si quieres usar procesamiento de documentos)
    ↓
[Python Script - Lematizador]
    ↓
[Table View] (para ver los resultados)
```

## Personalización

### Cambiar el Nombre de la Columna de Salida

En el script, busca esta línea:
```python
df['texto_lematizado'] = df[text_col].apply(lemmatize)
```

Cambia `'texto_lematizado'` por el nombre que prefieras.

### Especificar una Columna Manualmente

Si quieres especificar exactamente qué columna procesar, modifica el script:

```python
# En lugar de la detección automática, especifica directamente:
text_col = 'descriptionItem'  # Cambia por el nombre de tu columna
```

### Preservar Puntuación y Espacios

Si necesitas preservar la estructura del texto (puntuación, espacios), usa la función `lemmatize_text_preserve_structure` en el script completo (`lematizador_espanol_knime.py`).

### Filtrar Stop Words

Para eliminar stop words durante la lematización, modifica la función:

```python
def lemmatize(text):
    if pd.isna(text) or not text:
        return ""
    doc = nlp(str(text), disable=["ner", "parser"])
    # Filtrar stop words además de espacios y puntuación
    return " ".join([token.lemma_ for token in doc 
                     if not token.is_space and not token.is_punct and not token.is_stop])
```

## Solución de Problemas

### Error: "No se encontró ningún modelo de spaCy en español"

**Solución**: Asegúrate de haber descargado el modelo:
```bash
python -m spacy download es_core_news_sm
```

### Error: "ModuleNotFoundError: No module named 'spacy'"

**Solución**: Instala spaCy en el entorno de Python que KNIME está usando:
```bash
pip install spacy
```

### El script es muy lento

**Soluciones**:
1. Usa el modelo pequeño (`es_core_news_sm`) en lugar del mediano o grande
2. Procesa en lotes más pequeños
3. Desactiva componentes de spaCy que no necesitas (ya está configurado en el script)

### No detecta la columna correcta

**Solución**: Especifica manualmente el nombre de la columna en el script (ver sección de Personalización).

## Rendimiento

- **Velocidad aproximada**: 1000-5000 documentos por minuto (depende del hardware y longitud del texto)
- **Memoria**: El modelo pequeño usa ~40-50 MB de RAM
- **Recomendación**: Para datasets grandes (>100,000 registros), considera procesar en lotes

## Alternativas

Si spaCy es demasiado pesado para tu caso, puedes usar alternativas más ligeras:

### Opción 1: Simplemma (más ligero)
```python
import simplemma
from simplemma import lemmatize

langdata = simplemma.load_data('es')
lemmatized = lemmatize('palabras', langdata)
```

### Opción 2: NLTK (intermedio)
```python
from nltk.stem import SnowballStemmer
stemmer = SnowballStemmer('spanish')
stemmed = stemmer.stem('palabra')
```

**Nota**: NLTK usa stemming (raíz) en lugar de lematización (lema), que es menos preciso.

## Referencias

- [Documentación de spaCy](https://spacy.io/usage/models)
- [KNIME Python Integration Guide](https://docs.knime.com/latest/python_installation_guide/)
- [Modelos de spaCy en español](https://spacy.io/models/es)

---

*Última actualización: 2024*


