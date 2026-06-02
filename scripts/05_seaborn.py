# scripts/05_seaborn.py
# Visualizaciones estadísticas avanzadas con Seaborn - datos IMSS desde Atlas

import seaborn as sns
import matplotlib.pyplot as plt
import pandas as pd
from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()

OUTPUT = 'output/graficas'
os.makedirs(OUTPUT, exist_ok=True)

# Configuración de estilo Seaborn
sns.set_theme(style='whitegrid')
plt.rcParams.update({
    'axes.titlesize': 14,
    'axes.titleweight': 'bold',
    'axes.spines.top': False,
    'axes.spines.right': False
})

FUENTE = 'Fuente: IMSS / datamx.io (CC Zero)'


def obtener_df_desde_atlas(filtro_anio=None):
    """Carga datos desde MongoDB Atlas a un DataFrame de pandas"""
    client = MongoClient(os.getenv('MONGO_ATLAS_URI'))
    col = client[os.getenv('MONGO_ATLAS_DB')][os.getenv('COLECCION')]
    
    query = {}
    if filtro_anio:
        query = {'anio': {'$gte': filtro_anio}}
    
    # Proyectar solo las columnas necesarias
    datos = list(col.find(query, {
        '_id': 0,
        'entidad': 1,
        'anio': 1,
        'mes': 1,
        'region': 1,
        'sexo': 1,
        'total_asegurados': 1,
        'permanentes_urbanos': 1,
        'eventuales_urbanos': 1
    }))
    
    df = pd.DataFrame(datos)
    client.close()
    print(f'  📥 Cargados {len(df):,} registros desde Atlas')
    return df


# Gráfica 5: Heatmap — asegurados por entidad y año
def g5_heatmap(df):
    # Filtrar últimos 10 años
    df_rec = df[df['anio'] >= 2014].copy()
    
    # Crear tabla pivote
    pivot = df_rec.groupby(['entidad', 'anio'])['total_asegurados'].sum().unstack()
    pivot = pivot / 1e6  # Convertir a millones
    
    fig, ax = plt.subplots(figsize=(14, 12))
    
    # Crear heatmap
    sns.heatmap(pivot, annot=True, fmt='.1f', cmap='YlOrRd',
                linewidths=0.5, linecolor='white', ax=ax,
                cbar_kws={'label': 'Millones de trabajadores', 'shrink': 0.8})
    
    ax.set_title('Trabajadores Asegurados por Entidad y Año (millones)\n2014-2024',
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_xlabel('Año', fontsize=12)
    ax.set_ylabel('Entidad Federativa', fontsize=12)
    
    plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    plt.setp(ax.get_yticklabels(), fontsize=9)
    
    fig.text(0.99, 0.01, FUENTE, ha='right', fontsize=8, color='gray')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT}/05_heatmap_entidad_anio.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('  ✅ 05_heatmap_entidad_anio.png')


# Gráfica 6: Boxplot - distribución por región
def g6_boxplot_region(df):
    df_2024 = df[df['anio'] == 2024].copy()
    df_2024['asegurados_miles'] = df_2024['total_asegurados'] / 1e3
    
    colores_regiones = {'Norte': '#1A56DB', 'Centro': '#16A34A', 'Sur-Sureste': '#EA580C'}
    
    fig, ax = plt.subplots(figsize=(10, 7))
    
    sns.boxplot(data=df_2024, x='region', y='asegurados_miles',
                palette=colores_regiones, ax=ax, linewidth=1.5,
                width=0.6, showfliers=False)
    
    # Agregar swarmplot para ver todos los puntos
    sns.swarmplot(data=df_2024, x='region', y='asegurados_miles',
                  color='black', alpha=0.5, size=3, ax=ax)
    
    ax.set_title('Distribución de Asegurados por Región - 2024',
                 fontsize=14, fontweight='bold')
    ax.set_xlabel('Región', fontsize=12)
    ax.set_ylabel('Asegurados (miles)', fontsize=12)
    
    fig.text(0.99, 0.01, FUENTE, ha='right', fontsize=8, color='gray')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT}/06_boxplot_region_2024.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('  ✅ 06_boxplot_region_2024.png')


# Gráfica 7: Barplot - por sexo y región 2024
def g7_barplot_sexo_region(df):
    df_2024 = df[df['anio'] == 2024]
    
    # Agrupar por región y sexo
    res = df_2024.groupby(['region', 'sexo'])['total_asegurados'].sum().reset_index()
    res['asegurados_millones'] = res['total_asegurados'] / 1e6
    
    colores_sexo = {'Hombre': '#1A56DB', 'Mujer': '#E03C8A'}
    
    fig, ax = plt.subplots(figsize=(10, 7))
    
    sns.barplot(data=res, x='region', y='asegurados_millones', hue='sexo',
                palette=colores_sexo, ax=ax, edgecolor='white', linewidth=1.5)
    
    ax.set_title('Asegurados por Región y Sexo - 2024',
                 fontsize=14, fontweight='bold')
    ax.set_xlabel('Región', fontsize=12)
    ax.set_ylabel('Asegurados (millones)', fontsize=12)
    ax.legend(title='Sexo', title_fontsize=11)
    
    # Agregar etiquetas en las barras
    for container in ax.containers:
        ax.bar_label(container, fmt='%.1fM', padding=3, fontsize=9)
    
    fig.text(0.99, 0.01, FUENTE, ha='right', fontsize=8, color='gray')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT}/07_barplot_sexo_region_2024.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('  ✅ 07_barplot_sexo_region_2024.png')


# Gráfica 8: Lineplot - evolución por región
def g8_lineplot_region(df):
    # Filtrar desde 2010
    df_rec = df[df['anio'] >= 2010].copy()
    
    # Agrupar por año y región
    res = df_rec.groupby(['anio', 'region'])['total_asegurados'].sum().reset_index()
    res['asegurados_millones'] = res['total_asegurados'] / 1e6
    
    colores_regiones = {'Norte': '#1A56DB', 'Centro': '#16A34A', 'Sur-Sureste': '#EA580C'}
    
    fig, ax = plt.subplots(figsize=(14, 7))
    
    sns.lineplot(data=res, x='anio', y='asegurados_millones', hue='region',
                 palette=colores_regiones, marker='o', linewidth=2.5,
                 markersize=6, ax=ax)
    
    # Marcar COVID-19
    ax.axvline(x=2020, color='red', linestyle='--', alpha=0.6, linewidth=2, label='COVID-19')
    
    # Agregar banda de recesión COVID
    ax.axvspan(2020, 2021, alpha=0.1, color='red', label='Periodo COVID')
    
    ax.set_title('Evolución de Trabajadores Asegurados por Región (2010-2024)',
                 fontsize=14, fontweight='bold')
    ax.set_xlabel('Año', fontsize=12)
    ax.set_ylabel('Asegurados (millones)', fontsize=12)
    ax.legend(title='Región', title_fontsize=11, loc='upper left')
    ax.grid(True, alpha=0.3)
    
    fig.text(0.99, 0.01, FUENTE, ha='right', fontsize=8, color='gray')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT}/08_lineplot_evolucion_region.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('  ✅ 08_lineplot_evolucion_region.png')


def analisis_adicional(df):
    """Análisis estadístico adicional"""
    print('\n' + '='*55)
    print('📊 ANÁLISIS ESTADÍSTICO ADICIONAL')
    print('='*55)
    
    # Estadísticas por región
    print('\n📈 Estadísticas por región (2024):')
    df_2024 = df[df['anio'] == 2024]
    stats_region = df_2024.groupby('region')['total_asegurados'].agg(['mean', 'median', 'std'])
    stats_region = stats_region / 1e6
    stats_region.columns = ['Media (M)', 'Mediana (M)', 'Desv.Est. (M)']
    print(stats_region.round(2))
    
    # Correlación entre variables
    print('\n📊 Correlación entre variables (2024):')
    vars_correlacion = ['total_asegurados', 'permanentes_urbanos', 'eventuales_urbanos']
    correlacion = df_2024[vars_correlacion].corr()
    print(correlacion.round(3))


if __name__ == '__main__':
    print('\n' + '='*55)
    print('🎨 GENERANDO VISUALIZACIONES CON SEABORN')
    print('='*55 + '\n')
    
    print('Cargando datos desde MongoDB Atlas...')
    df = obtener_df_desde_atlas(filtro_anio=2010)
    
    print('\nGenerando gráficas...\n')
    g5_heatmap(df)
    g6_boxplot_region(df)
    g7_barplot_sexo_region(df)
    g8_lineplot_region(df)
    
    # Análisis adicional
    analisis_adicional(df)
    
    print('\n' + '='*55)
    print('✅ 4 gráficas de seaborn guardadas en output/graficas/')
    print(f'📁 Ubicación: {os.path.abspath(OUTPUT)}')
    print('='*55)