# scripts/03_pipelines.py
# Aggregation Pipelines del IMSS ejecutados desde Python con pymongo

from pymongo import MongoClient
from dotenv import load_dotenv
import os
import pandas as pd

load_dotenv()

# Usamos solo Atlas
MONGO_ATLAS_URI = os.getenv('MONGO_ATLAS_URI')
MONGO_ATLAS_DB = os.getenv('MONGO_ATLAS_DB')
COLECCION = os.getenv('COLECCION')


def conectar_atlas():
    """Conecta a MongoDB Atlas"""
    client = MongoClient(MONGO_ATLAS_URI)
    return client[MONGO_ATLAS_DB][COLECCION]


# Pipeline 1 - Top entidades por asegurados (2024)
def p1_por_entidad(col, anio=2024) -> pd.DataFrame:
    resultados = list(col.aggregate([
        {'$match': {'anio': anio}},
        {'$group': {'_id': '$entidad', 'total': {'$sum': '$total_asegurados'}}},
        {'$sort': {'total': -1}}
    ]))
    return pd.DataFrame(resultados).rename(columns={'_id': 'entidad', 'total': 'asegurados'})


# Pipeline 2 - Evolución mensual nacional
def p2_evolucion_temporal(col) -> pd.DataFrame:
    resultados = list(col.aggregate([
        {'$group': {
            '_id': {'anio': '$anio', 'mes': '$mes'},
            'total': {'$sum': '$total_asegurados'}
        }},
        {'$sort': {'_id.anio': 1, '_id.mes': 1}},
        {'$project': {
            '_id': 0, 
            'anio': '$_id.anio', 
            'mes': '$_id.mes', 
            'total': 1
        }}
    ]))
    return pd.DataFrame(resultados)


# Pipeline 3 - Por sexo
def p3_por_sexo(col) -> pd.DataFrame:
    resultados = list(col.aggregate([
        {'$group': {
            '_id': '$sexo',
            'total': {'$sum': '$total_asegurados'},
            'promedio': {'$avg': '$total_asegurados'}
        }},
        {'$sort': {'total': -1}}
    ]))
    return pd.DataFrame(resultados).rename(columns={'_id': 'sexo'})


# Pipeline 4 - Tipo de trabajador 2024
def p4_tipo_trabajador(col, anio=2024) -> dict:
    resultados = list(col.aggregate([
        {'$match': {'anio': anio}},
        {'$group': {
            '_id': None,
            'permanentes_urbanos': {'$sum': '$permanentes_urbanos'},
            'permanentes_campo': {'$sum': '$permanentes_campo'},
            'eventuales_urbanos': {'$sum': '$eventuales_urbanos'},
            'eventuales_campo': {'$sum': '$eventuales_campo'},
            'total': {'$sum': '$total_asegurados'}
        }}
    ]))
    return resultados[0] if resultados else {}


# Pipeline 5 - Por región con masa salarial
def p5_por_region(col, anio=2024) -> pd.DataFrame:
    resultados = list(col.aggregate([
        {'$match': {'anio': anio}},
        {'$group': {
            '_id': '$region',
            'total': {'$sum': '$total_asegurados'},
            'masa_salarial': {'$sum': '$masa_salarial_total'}
        }},
        {'$sort': {'total': -1}}
    ]))
    return pd.DataFrame(resultados).rename(columns={'_id': 'region'})


# Pipeline 6 - Top crecimiento 2015 vs 2024
def p6_top_crecimiento(col) -> pd.DataFrame:
    resultados = list(col.aggregate([
        {'$match': {'anio': {'$in': [2015, 2024]}}},
        {'$group': {
            '_id': {'entidad': '$entidad', 'anio': '$anio'},
            'total': {'$sum': '$total_asegurados'}
        }},
        {'$group': {
            '_id': '$_id.entidad',
            'datos': {'$push': {'anio': '$_id.anio', 'total': '$total'}}
        }},
        {'$project': {
            'entidad': '$_id',
            'crecimiento_abs': {
                '$subtract': [
                    {'$arrayElemAt': ['$datos.total', 1]},
                    {'$arrayElemAt': ['$datos.total', 0]}
                ]
            },
            'asegurados_2015': {'$arrayElemAt': ['$datos.total', 0]},
            'asegurados_2024': {'$arrayElemAt': ['$datos.total', 1]}
        }},
        {'$sort': {'crecimiento_abs': -1}},
        {'$limit': 10}
    ]))
    return pd.DataFrame(resultados)


# Pipeline 7 adicional - Salario promedio por entidad (2024)
def p7_salario_promedio_entidad(col, anio=2024) -> pd.DataFrame:
    resultados = list(col.aggregate([
        {'$match': {'anio': anio}},
        {'$group': {
            '_id': '$entidad',
            'total_asegurados': {'$sum': '$total_asegurados'},
            'total_masa_salarial': {'$sum': '$masa_salarial_total'}
        }},
        {'$project': {
            'entidad': '$_id',
            'total_asegurados': 1,
            'total_masa_salarial': 1,
            'salario_promedio': {
                '$divide': ['$total_masa_salarial', '$total_asegurados']
            }
        }},
        {'$sort': {'salario_promedio': -1}}
    ]))
    return pd.DataFrame(resultados)


def ejecutar_todos_los_pipelines():
    """Ejecuta todos los pipelines y muestra resultados"""
    print('='*60)
    print('🔍 EJECUTANDO PIPELINES DE ANÁLISIS')
    print('='*60)
    
    col = conectar_atlas()
    
    # Pipeline 1
    print('\n📊 P1 - Top entidades por asegurados (2024):')
    df1 = p1_por_entidad(col)
    print(df1.head(10).to_string(index=False))
    
    # Pipeline 2
    print('\n📈 P2 - Evolución temporal (primeros 6 meses):')
    df2 = p2_evolucion_temporal(col)
    print(df2.head(6).to_string(index=False))
    
    # Pipeline 3
    print('\n👥 P3 - Distribución por sexo:')
    df3 = p3_por_sexo(col)
    print(df3.to_string(index=False))
    
    # Pipeline 4
    print('\n💼 P4 - Tipo de trabajador (2024):')
    p4 = p4_tipo_trabajador(col)
    for key, value in p4.items():
        if key != '_id':
            print(f'   {key}: {value:,.0f}')
    
    # Pipeline 5
    print('\n🗺️ P5 - Por región (2024):')
    df5 = p5_por_region(col)
    print(df5.to_string(index=False))
    
    # Pipeline 6
    print('\n🚀 P6 - Top crecimiento 2015 vs 2024:')
    df6 = p6_top_crecimiento(col)
    print(df6.head(10).to_string(index=False))
    
    # Pipeline 7
    print('\n💰 P7 - Salario promedio por entidad (2024) - Top 5:')
    df7 = p7_salario_promedio_entidad(col)
    print(df7.head(5).to_string(index=False))
    print(f'\n   Salario promedio nacional: ${df7["salario_promedio"].mean():,.2f}')
    
    return {
        'p1': df1,
        'p2': df2,
        'p3': df3,
        'p4': p4,
        'p5': df5,
        'p6': df6,
        'p7': df7
    }


if __name__ == '__main__':
    resultados = ejecutar_todos_los_pipelines()
    
    print('\n' + '='*60)
    print('✅ PIPELINES EJECUTADOS CORRECTAMENTE')
    print('='*60)