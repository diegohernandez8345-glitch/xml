# scripts/04_matplotlib.py
# Visualizaciones con Matplotlib – datos IMSS desde MongoDB Atlas

import matplotlib.pyplot as plt
import pandas as pd
import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

OUTPUT = 'output/graficas'
os.makedirs(OUTPUT, exist_ok=True)

# Configuración de estilo
plt.rcParams.update({
    'font.size': 11,
    'axes.titlesize': 14,
    'axes.titleweight': 'bold',
    'axes.spines.top': False,
    'axes.spines.right': False
})

FUENTE = 'Fuente: IMSS / datamx.io (CC Zero)'


def conectar_atlas():
    client = MongoClient(os.getenv('MONGO_ATLAS_URI'))
    return client[os.getenv('MONGO_ATLAS_DB')][os.getenv('COLECCION')]


# Pipeline 1 - Top entidades
def p1_por_entidad(col, anio=2024):
    return list(col.aggregate([
        {'$match': {'anio': anio}},
        {'$group': {'_id': '$entidad', 'total': {'$sum': '$total_asegurados'}}},
        {'$sort': {'total': -1}}
    ]))


# Pipeline 2 - Evolución temporal
def p2_evolucion_temporal(col):
    return list(col.aggregate([
        {'$group': {
            '_id': {'anio': '$anio', 'mes': '$mes'},
            'total': {'$sum': '$total_asegurados'}
        }},
        {'$sort': {'_id.anio': 1, '_id.mes': 1}},
        {'$project': {'_id': 0, 'anio': '$_id.anio', 'mes': '$_id.mes', 'total': 1}}
    ]))


# Pipeline 3 - Por sexo
def p3_por_sexo(col):
    return list(col.aggregate([
        {'$group': {
            '_id': '$sexo',
            'total': {'$sum': '$total_asegurados'}
        }}
    ]))


# Pipeline 4 - Tipo trabajador
def p4_tipo_trabajador(col, anio=2024):
    return list(col.aggregate([
        {'$match': {'anio': anio}},
        {'$group': {
            '_id': None,
            'permanentes_urbanos': {'$sum': '$permanentes_urbanos'},
            'permanentes_campo': {'$sum': '$permanentes_campo'},
            'eventuales_urbanos': {'$sum': '$eventuales_urbanos'},
            'eventuales_campo': {'$sum': '$eventuales_campo'},
        }}
    ]))


# Gráfica 1: Barras horizontales – Top entidades 2024
def g1_top_entidades(col):
    datos = p1_por_entidad(col, anio=2024)
    entidades = [d['_id'] for d in datos[:15]]
    totales = [d['total'] / 1e6 for d in datos[:15]]
    
    fig, ax = plt.subplots(figsize=(12, 8))
    bars = ax.barh(entidades, totales, color='#1A56DB', edgecolor='white', height=0.7)
    ax.set_xlabel('Trabajadores asegurados (millones)', fontsize=12)
    ax.set_title('Trabajadores Asegurados por Entidad Federativa – 2024', fontsize=14, fontweight='bold')
    ax.bar_label(bars, fmt='%.1fM', padding=4, fontsize=9)
    ax.invert_yaxis()
    fig.text(0.99, 0.01, FUENTE, ha='right', fontsize=8, color='gray')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT}/01_top_entidades_2024.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('  ✅ 01_top_entidades_2024.png')


# Gráfica 2: Línea – Evolución temporal
def g2_evolucion(col):
    datos = p2_evolucion_temporal(col)
    df = pd.DataFrame(datos)
    df_filtrado = df[df['anio'] >= 2010]
    df_filtrado['fecha'] = df_filtrado['anio'].astype(str) + '-' + df_filtrado['mes'].astype(str).str.zfill(2)
    
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(df_filtrado['fecha'], df_filtrado['total'] / 1e6, color='#1A56DB', linewidth=2)
    ax.fill_between(df_filtrado['fecha'], df_filtrado['total'] / 1e6, alpha=0.2, color='#1A56DB')
    ax.axvline(x='2020-03', color='red', linestyle='--', alpha=0.7, linewidth=2, label='COVID-19')
    ax.set_title('Evolución Mensual de Trabajadores Asegurados (Nacional)', fontsize=14, fontweight='bold')
    ax.set_ylabel('Millones de asegurados')
    ax.legend()
    
    # Mostrar cada 24 meses
    step = 24
    ticks_pos = list(range(0, len(df_filtrado), step))
    ax.set_xticks(ticks_pos)
    ax.set_xticklabels([df_filtrado['fecha'].iloc[i] for i in ticks_pos], rotation=45, ha='right')
    
    fig.text(0.99, 0.01, FUENTE, ha='right', fontsize=8, color='gray')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT}/02_evolucion_temporal.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('  ✅ 02_evolucion_temporal.png')


# Gráfica 3: Pastel - Distribución por sexo
def g3_por_sexo(col):
    datos = p3_por_sexo(col)
    labels = [d['_id'] for d in datos]
    sizes = [d['total'] for d in datos]
    colors = ['#1A56DB', '#E03C8A']
    explode = (0.05, 0)
    
    fig, ax = plt.subplots(figsize=(7, 7))
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, colors=colors, explode=explode,
        autopct='%1.1f%%', startangle=90,
        wedgeprops={'edgecolor': 'white', 'linewidth': 2}
    )
    for at in autotexts:
        at.set_fontsize(12)
        at.set_color('white')
        at.set_fontweight('bold')
    ax.set_title('Distribución de Asegurados por Sexo\n(Acumulado 1997-2026)', fontsize=14, fontweight='bold')
    fig.text(0.99, 0.01, FUENTE, ha='right', fontsize=8, color='gray')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT}/03_por_sexo.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('  ✅ 03_por_sexo.png')


# Gráfica 4: Barras - Tipo de trabajador
def g4_tipo_trabajador(col):
    datos = p4_tipo_trabajador(col, anio=2024)[0]
    categorias = ['Permanentes\nUrbanos', 'Permanentes\nCampo', 'Eventuales\nUrbanos', 'Eventuales\nCampo']
    valores = [
        datos['permanentes_urbanos'] / 1e6,
        datos['permanentes_campo'] / 1e6,
        datos['eventuales_urbanos'] / 1e6,
        datos['eventuales_campo'] / 1e6
    ]
    colores = ['#1A56DB', '#3B82F6', '#EA580C', '#F97316']
    
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(categorias, valores, color=colores, edgecolor='white', width=0.6)
    ax.set_title('Trabajadores Asegurados por Tipo - 2024', fontsize=14, fontweight='bold')
    ax.set_ylabel('Millones de trabajadores')
    ax.bar_label(bars, fmt='%.1fM', padding=4, fontsize=11)
    fig.text(0.99, 0.01, FUENTE, ha='right', fontsize=8, color='gray')
    plt.tight_layout()
    plt.savefig(f'{OUTPUT}/04_tipo_trabajador_2024.png', dpi=150, bbox_inches='tight')
    plt.close()
    print('  ✅ 04_tipo_trabajador_2024.png')


if __name__ == '__main__':
    print('\n' + '='*50)
    print('📊 GENERANDO VISUALIZACIONES CON MATPLOTLIB')
    print('='*50 + '\n')
    
    col = conectar_atlas()
    
    g1_top_entidades(col)
    g2_evolucion(col)
    g3_por_sexo(col)
    g4_tipo_trabajador(col)
    
    print('\n✅ 4 gráficas de matplotlib guardadas en output/graficas/')