"""
Script para cargar el dataset ONCAE con descripciones de columnas
"""

import pandas as pd

# Diccionario de descripciones
DESCRIPCIONES = {
    'ocidCompra': 'OCID (Open Contracting ID) - Identificador único global del proceso de contratación según el estándar OCDS',
    'idCompra': 'Identificador interno del proceso de compra/contratación en el sistema HonduCompras',
    'tenderID': 'Identificador único de la licitación (tender). La licitación es la etapa donde se publica la convocatoria y se reciben ofertas',
    'tenderStatus': 'Estado actual de la licitación. Valores: complete (completada), cancelled (cancelada), unsuccessful (fallida)',
    'tenderStartDate': 'Fecha y hora de inicio del proceso de licitación (publicación de la convocatoria)',
    'tenderEndDate': 'Fecha y hora de cierre del proceso de licitación (último momento para recibir ofertas)',
    'enquiryStartDate': 'Fecha de inicio del período de consultas/preparación, donde los proveedores pueden hacer preguntas sobre la licitación',
    'enquiryEndDate': 'Fecha de fin del período de consultas/preparación',
    'procurementMethod': 'Método de contratación utilizado. Valores: open (abierto), selective (selectivo), limited (limitado), direct (directo)',
    'procurementMethodDetails': 'Detalles específicos del método de contratación según la normativa hondureña',
    'awardsID': 'Identificador único de la adjudicación (award). La adjudicación es la etapa donde se selecciona al proveedor ganador',
    'dateCompra': 'Fecha y hora de la compra/contrato. Representa cuando se formalizó el contrato con el proveedor',
    'buyerID': 'Identificador único de la entidad compradora (buyer) - organización gubernamental que realiza la compra',
    'nameBuyer': 'Nombre completo de la entidad compradora (organización gubernamental)',
    'idUnidadBuyer': 'Identificador de la unidad u oficina específica dentro de la entidad compradora. Usa la extensión memberOf de OCDS',
    'nameUnidadBuyer': 'Nombre de la unidad u oficina específica dentro de la entidad compradora',
    'nameProcuringEntity': 'Nombre de la entidad que gestiona el proceso de contratación (puede ser diferente del comprador final)',
    'idSupplier': 'Identificador único del proveedor/contratista. En Honduras, generalmente formato HN-RTN-{número}',
    'nameSupplier': 'Nombre completo o razón social del proveedor/contratista',
    'itemID': 'Identificador único del artículo/item dentro del contrato. Cada contrato puede tener múltiples artículos',
    'descriptionItem': 'Descripción detallada del artículo/item que se está comprando en la licitación',
    'descriptionItemCompra': 'Descripción del artículo/item en el momento de la compra/contrato (puede diferir de la descripción en la licitación)',
    'quantityItem': 'Cantidad del artículo/item especificada en la licitación',
    'itemQuantityCompra': 'Cantidad del artículo/item en el momento de la compra/contrato (puede diferir de la cantidad en la licitación)',
    'unitItem': 'Unidad de medida del artículo/item (ej: unidad, kilogramo, litro, servicio)',
    'priceItemCompra': 'Precio unitario del artículo/item en el momento de la compra/contrato',
    'classificationID': 'Identificador numérico de la clasificación del producto/servicio según el esquema de clasificación',
    'schemeClassification': 'Esquema o estándar de clasificación utilizado. Valores: UNSPSC, CPV, etc.',
    'descriptionClassification': 'Descripción textual de la categoría de clasificación del producto/servicio según el esquema utilizado',
}

def cargar_dataset_con_descripciones(ruta='data/licitaciones_2024_oncae.csv'):
    """
    Carga el dataset ONCAE con descripciones de columnas incluidas
    
    Parameters:
    -----------
    ruta : str
        Ruta al archivo CSV del dataset
    
    Returns:
    --------
    pd.DataFrame
        DataFrame con el dataset cargado
    dict
        Diccionario con las descripciones de las columnas
    """
    # Cargar datos
    df = pd.read_csv(ruta, encoding='latin-1', low_memory=False)
    
    # Agregar descripciones como atributo del DataFrame
    df.attrs['descripciones'] = DESCRIPCIONES
    
    return df, DESCRIPCIONES

def mostrar_descripcion_columna(df, nombre_columna):
    """
    Muestra la descripción de una columna específica
    
    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame con el dataset
    nombre_columna : str
        Nombre de la columna a describir
    """
    if nombre_columna in df.columns:
        descripciones = df.attrs.get('descripciones', DESCRIPCIONES)
        if nombre_columna in descripciones:
            print(f"\nColumna: {nombre_columna}")
            print(f"Descripción: {descripciones[nombre_columna]}")
        else:
            print(f"No hay descripción disponible para la columna '{nombre_columna}'")
    else:
        print(f"La columna '{nombre_columna}' no existe en el dataset")

def listar_columnas_con_descripciones(df):
    """
    Lista todas las columnas con sus descripciones
    
    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame con el dataset
    """
    descripciones = df.attrs.get('descripciones', DESCRIPCIONES)
    print("\n" + "="*80)
    print("COLUMNAS DEL DATASET CON DESCRIPCIONES")
    print("="*80 + "\n")
    
    for i, col in enumerate(df.columns, 1):
        desc = descripciones.get(col, 'Sin descripción disponible')
        print(f"{i:2d}. {col}")
        print(f"    {desc}\n")

if __name__ == "__main__":
    # Ejemplo de uso
    df, descripciones = cargar_dataset_con_descripciones()
    print(f"Dataset cargado: {df.shape[0]:,} filas, {df.shape[1]} columnas\n")
    listar_columnas_con_descripciones(df)
