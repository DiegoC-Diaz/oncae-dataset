"""
Análisis Exploratorio de Datos (EDA) para dataset ONCAE
Dataset de licitaciones públicas de Honduras siguiendo el estándar OCDS
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import warnings

warnings.filterwarnings('ignore')

# Configuración de visualización
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 10

# Configuración para mostrar todas las columnas
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', 100)
pd.set_option('display.width', None)
pd.set_option('display.max_colwidth', 50)

def detectar_encoding(archivo):
    """Intenta detectar la codificación del archivo"""
    encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1', 'utf-8-sig']
    for enc in encodings:
        try:
            with open(archivo, 'r', encoding=enc) as f:
                f.read(10000)  # Lee los primeros 10KB
            return enc
        except:
            continue
    return 'latin-1'  # Por defecto

def cargar_datos(ruta_archivo):
    """Carga el dataset con la codificación correcta"""
    print("="*80)
    print("CARGANDO DATOS")
    print("="*80)
    
    encoding = detectar_encoding(ruta_archivo)
    print(f"\nCodificación detectada: {encoding}")
    
    try:
        df = pd.read_csv(ruta_archivo, encoding=encoding, low_memory=False)
        print(f"✓ Datos cargados exitosamente")
        return df
    except Exception as e:
        print(f"✗ Error al cargar datos: {e}")
        return None

def exploracion_basica(df):
    """Realiza una exploración básica del dataset"""
    print("\n" + "="*80)
    print("1. EXPLORACIÓN BÁSICA")
    print("="*80)
    
    print(f"\n📊 Dimensiones del dataset:")
    print(f"   - Filas: {df.shape[0]:,}")
    print(f"   - Columnas: {df.shape[1]}")
    
    print(f"\n📋 Información general:")
    print(f"   - Memoria usada: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
    
    print(f"\n📝 Tipos de datos:")
    tipos = df.dtypes.value_counts()
    for tipo, cantidad in tipos.items():
        print(f"   - {tipo}: {cantidad} columnas")
    
    print(f"\n📌 Columnas del dataset:")
    print(f"   Total: {len(df.columns)}")
    print("\n   Primeras 20 columnas:")
    for i, col in enumerate(df.columns[:20], 1):
        print(f"   {i:2d}. {col}")
    if len(df.columns) > 20:
        print(f"   ... y {len(df.columns) - 20} columnas más")

def valores_faltantes(df):
    """Analiza valores faltantes en el dataset"""
    print("\n" + "="*80)
    print("2. VALORES FALTANTES")
    print("="*80)
    
    missing = df.isnull().sum()
    missing_pct = (missing / len(df)) * 100
    
    missing_df = pd.DataFrame({
        'Columna': missing.index,
        'Valores_Faltantes': missing.values,
        'Porcentaje': missing_pct.values
    })
    missing_df = missing_df[missing_df['Valores_Faltantes'] > 0].sort_values(
        'Valores_Faltantes', ascending=False
    )
    
    if len(missing_df) > 0:
        print(f"\n⚠️  Columnas con valores faltantes: {len(missing_df)}")
        print("\n   Top 20 columnas con más valores faltantes:")
        print(missing_df.head(20).to_string(index=False))
        
        # Visualización
        if len(missing_df) > 0:
            plt.figure(figsize=(12, 8))
            top_missing = missing_df.head(20)
            plt.barh(range(len(top_missing)), top_missing['Porcentaje'])
            plt.yticks(range(len(top_missing)), top_missing['Columna'])
            plt.xlabel('Porcentaje de valores faltantes (%)')
            plt.title('Top 20 Columnas con Valores Faltantes')
            plt.gca().invert_yaxis()
            plt.tight_layout()
            plt.savefig('valores_faltantes.png', dpi=150, bbox_inches='tight')
            print("\n   ✓ Gráfico guardado: valores_faltantes.png")
    else:
        print("\n✓ No hay valores faltantes en el dataset")

def estadisticas_descriptivas(df):
    """Genera estadísticas descriptivas para columnas numéricas"""
    print("\n" + "="*80)
    print("3. ESTADÍSTICAS DESCRIPTIVAS (Columnas Numéricas)")
    print("="*80)
    
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    
    if len(numeric_cols) > 0:
        print(f"\n📊 Columnas numéricas encontradas: {len(numeric_cols)}")
        print("\n   Primeras 10 columnas numéricas:")
        for i, col in enumerate(numeric_cols[:10], 1):
            print(f"   {i:2d}. {col}")
        if len(numeric_cols) > 10:
            print(f"   ... y {len(numeric_cols) - 10} columnas más")
        
        print("\n📈 Estadísticas descriptivas (primeras 10 columnas numéricas):")
        print(df[numeric_cols[:10]].describe().to_string())
    else:
        print("\n⚠️  No se encontraron columnas numéricas")

def analisis_columnas_categoricas(df):
    """Analiza columnas categóricas"""
    print("\n" + "="*80)
    print("4. ANÁLISIS DE COLUMNAS CATEGÓRICAS")
    print("="*80)
    
    categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
    
    if len(categorical_cols) > 0:
        print(f"\n📋 Columnas categóricas encontradas: {len(categorical_cols)}")
        
        print("\n   Valores únicos por columna (primeras 15 columnas):")
        for col in categorical_cols[:15]:
            n_unique = df[col].nunique()
            n_null = df[col].isnull().sum()
            print(f"   - {col}: {n_unique:,} valores únicos, {n_null:,} nulos")
        
        # Columnas con pocos valores únicos (potencialmente categóricas)
        low_cardinality = [col for col in categorical_cols 
                          if df[col].nunique() <= 20 and df[col].nunique() > 0]
        
        if len(low_cardinality) > 0:
            print(f"\n   Columnas con baja cardinalidad (≤20 valores únicos): {len(low_cardinality)}")
            for col in low_cardinality[:10]:
                print(f"\n   📌 {col}:")
                print(f"      Valores únicos: {df[col].value_counts().head(10).to_dict()}")
    else:
        print("\n⚠️  No se encontraron columnas categóricas")

def buscar_columnas_clave(df):
    """Busca columnas que podrían ser clave según el estándar OCDS"""
    print("\n" + "="*80)
    print("5. BÚSQUEDA DE COLUMNAS CLAVE (OCDS)")
    print("="*80)
    
    # Palabras clave relacionadas con OCDS
    keywords = {
        'identificadores': ['id', 'ocid', 'identifier', 'codigo', 'código'],
        'valores': ['value', 'amount', 'monto', 'precio', 'valor', 'price'],
        'moneda': ['currency', 'moneda'],
        'fechas': ['date', 'fecha', 'time'],
        'comprador': ['buyer', 'comprador', 'purchaser'],
        'proveedor': ['supplier', 'proveedor', 'vendor', 'contratista'],
        'contrato': ['contract', 'contrato'],
        'licitacion': ['tender', 'licitacion', 'licitación', 'bidding'],
        'adjudicacion': ['award', 'adjudicacion', 'adjudicación'],
        'entidad': ['party', 'parte', 'organization', 'organizacion', 'entidad']
    }
    
    print("\n🔍 Columnas relacionadas con conceptos OCDS:")
    
    for categoria, palabras in keywords.items():
        matches = []
        for col in df.columns:
            col_lower = str(col).lower()
            if any(palabra in col_lower for palabra in palabras):
                matches.append(col)
        
        if matches:
            print(f"\n   📌 {categoria.upper()}:")
            for match in matches[:10]:  # Mostrar máximo 10 por categoría
                print(f"      - {match}")
            if len(matches) > 10:
                print(f"      ... y {len(matches) - 10} columnas más")

def resumen_columnas_importantes(df):
    """Crea un resumen de columnas que podrían ser importantes para el análisis"""
    print("\n" + "="*80)
    print("6. RESUMEN DE COLUMNAS IMPORTANTES")
    print("="*80)
    
    # Buscar columnas que contengan palabras clave importantes
    importantes = []
    
    palabras_importantes = ['monto', 'valor', 'amount', 'precio', 'price', 
                           'comprador', 'buyer', 'proveedor', 'supplier',
                           'fecha', 'date', 'moneda', 'currency', 'estado', 'status']
    
    for col in df.columns:
        col_lower = str(col).lower()
        if any(palabra in col_lower for palabra in palabras_importantes):
            importantes.append(col)
    
    if importantes:
        print(f"\n📊 Columnas potencialmente importantes para análisis: {len(importantes)}")
        print("\n   Detalles de columnas importantes:")
        for col in importantes:
            print(f"\n   📌 {col}:")
            print(f"      Tipo: {df[col].dtype}")
            print(f"      Valores únicos: {df[col].nunique():,}")
            print(f"      Valores faltantes: {df[col].isnull().sum():,} ({df[col].isnull().sum()/len(df)*100:.2f}%)")
            
            if df[col].dtype in ['int64', 'float64']:
                print(f"      Min: {df[col].min():,.2f}, Max: {df[col].max():,.2f}")
                print(f"      Media: {df[col].mean():,.2f}, Mediana: {df[col].median():,.2f}")
            elif df[col].dtype == 'object':
                print(f"      Valores más frecuentes:")
                for val, count in df[col].value_counts().head(5).items():
                    print(f"         - {val}: {count:,} ({count/len(df)*100:.2f}%)")

def generar_reporte_completo(df, nombre_archivo='reporte_eda.txt'):
    """Genera un reporte completo en archivo de texto"""
    print("\n" + "="*80)
    print("7. GENERANDO REPORTE COMPLETO")
    print("="*80)
    
    with open(nombre_archivo, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("REPORTE DE ANÁLISIS EXPLORATORIO DE DATOS - ONCAE\n")
        f.write("="*80 + "\n\n")
        
        f.write(f"Fecha de análisis: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write(f"DIMENSIONES:\n")
        f.write(f"  - Filas: {df.shape[0]:,}\n")
        f.write(f"  - Columnas: {df.shape[1]}\n\n")
        
        f.write(f"COLUMNAS:\n")
        for i, col in enumerate(df.columns, 1):
            f.write(f"  {i:3d}. {col}\n")
        
        f.write(f"\nTIPOS DE DATOS:\n")
        tipos = df.dtypes.value_counts()
        for tipo, cantidad in tipos.items():
            f.write(f"  - {tipo}: {cantidad} columnas\n")
        
        f.write(f"\nVALORES FALTANTES:\n")
        missing = df.isnull().sum()
        missing_pct = (missing / len(df)) * 100
        missing_df = pd.DataFrame({
            'Columna': missing.index,
            'Valores_Faltantes': missing.values,
            'Porcentaje': missing_pct.values
        })
        missing_df = missing_df[missing_df['Valores_Faltantes'] > 0].sort_values(
            'Valores_Faltantes', ascending=False
        )
        if len(missing_df) > 0:
            f.write(missing_df.to_string(index=False))
        else:
            f.write("  No hay valores faltantes\n")
    
    print(f"\n✓ Reporte guardado: {nombre_archivo}")

def main():
    """Función principal"""
    print("\n" + "="*80)
    print("ANÁLISIS EXPLORATORIO DE DATOS - DATASET ONCAE")
    print("Estándar OCDS - Licitaciones Públicas de Honduras")
    print("="*80)
    
    # Ruta del archivo
    ruta_archivo = Path('data/licitaciones_2024_oncae.csv')
    
    if not ruta_archivo.exists():
        print(f"\n✗ Error: No se encontró el archivo {ruta_archivo}")
        return
    
    # Cargar datos
    df = cargar_datos(ruta_archivo)
    
    if df is None:
        return
    
    # Realizar exploración
    exploracion_basica(df)
    valores_faltantes(df)
    estadisticas_descriptivas(df)
    analisis_columnas_categoricas(df)
    buscar_columnas_clave(df)
    resumen_columnas_importantes(df)
    generar_reporte_completo(df)
    
    print("\n" + "="*80)
    print("✓ ANÁLISIS EXPLORATORIO COMPLETADO")
    print("="*80)
    print("\nArchivos generados:")
    print("  - reporte_eda.txt: Reporte completo en texto")
    print("  - valores_faltantes.png: Gráfico de valores faltantes")
    print("\n")

if __name__ == "__main__":
    main()

