# scripts/06_exportar_xml.py
# Exportación de resultados de MongoDB a XML validado con XSD

from lxml import etree
from datetime import datetime
from dotenv import load_dotenv
import os
import glob
import pandas as pd
from pymongo import MongoClient

load_dotenv()

OUTPUT_XML = 'output/reporte_imss.xml'
XSD_PATH = 'scripts/reporte_imss.xsd'
URL_DATASET = os.getenv('DATASET_URL', 'https://datamx.io/dataset/trabajadores-permanentes-y-eventuales')


def conectar_atlas():
    """Conecta a MongoDB Atlas"""
    client = MongoClient(os.getenv('MONGO_ATLAS_URI'))
    return client[os.getenv('MONGO_ATLAS_DB')][os.getenv('COLECCION')]


def ejecutar_pipelines(col):
    """Ejecuta todos los pipelines necesarios para el XML"""
    print('  🔍 Ejecutando pipelines...')
    
    # P1: Top entidades 2024
    p1 = list(col.aggregate([
        {'$match': {'anio': 2024}},
        {'$group': {'_id': '$entidad', 'total': {'$sum': '$total_asegurados'}}},
        {'$sort': {'total': -1}}
    ]))
    
    # P2: Evolución temporal (solo primeros y últimos 6)
    p2_completo = list(col.aggregate([
        {'$group': {
            '_id': {'anio': '$anio', 'mes': '$mes'},
            'total': {'$sum': '$total_asegurados'}
        }},
        {'$sort': {'_id.anio': 1, '_id.mes': 1}}
    ]))
    p2 = p2_completo[:6] + p2_completo[-6:]
    
    # P3: Por sexo
    p3 = list(col.aggregate([
        {'$group': {
            '_id': '$sexo',
            'total': {'$sum': '$total_asegurados'},
            'promedio': {'$avg': '$total_asegurados'}
        }}
    ]))
    
    # P4: Tipo trabajador 2024
    p4 = list(col.aggregate([
        {'$match': {'anio': 2024}},
        {'$group': {
            '_id': None,
            'perm_urbanos': {'$sum': '$permanentes_urbanos'},
            'perm_campo': {'$sum': '$permanentes_campo'},
            'even_urbanos': {'$sum': '$eventuales_urbanos'},
            'even_campo': {'$sum': '$eventuales_campo'}
        }}
    ]))
    
    # P5: Por región 2024
    p5 = list(col.aggregate([
        {'$match': {'anio': 2024}},
        {'$group': {
            '_id': '$region',
            'total': {'$sum': '$total_asegurados'},
            'masa_salarial': {'$sum': '$masa_salarial_total'}
        }}
    ]))
    
    # P6: Top crecimiento 2015 vs 2024
    p6 = list(col.aggregate([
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
    
    return {'p1': p1, 'p2': p2, 'p3': p3, 'p4': p4, 'p5': p5, 'p6': p6}


def calcular_resumen_ejecutivo(col):
    """Calcula métricas para el resumen ejecutivo"""
    print('  📊 Calculando resumen ejecutivo...')
    
    # Top entidad 2024
    top_entidad = list(col.aggregate([
        {'$match': {'anio': 2024}},
        {'$group': {'_id': '$entidad', 'total': {'$sum': '$total_asegurados'}}},
        {'$sort': {'total': -1}},
        {'$limit': 1}
    ]))
    
    # Porcentaje mujeres
    sexo = list(col.aggregate([
        {'$group': {'_id': '$sexo', 'total': {'$sum': '$total_asegurados'}}}
    ]))
    total_general = sum(s['total'] for s in sexo)
    mujeres = next((s['total'] for s in sexo if s['_id'] == 'Mujer'), 0)
    pct_mujeres = (mujeres / total_general) * 100
    
    # Región con mayor masa salarial
    region_masa = list(col.aggregate([
        {'$match': {'anio': 2024}},
        {'$group': {
            '_id': '$region',
            'masa_salarial': {'$sum': '$masa_salarial_total'}
        }},
        {'$sort': {'masa_salarial': -1}},
        {'$limit': 1}
    ]))
    
    # Mayor crecimiento 2015-2024
    crecimiento = list(col.aggregate([
        {'$match': {'anio': {'$in': [2015, 2024]}}},
        {'$group': {
            '_id': {'entidad': '$entidad', 'anio': '$anio'},
            'total': {'$sum': '$total_asegurados'}
        }},
        {'$group': {
            '_id': '$_id.entidad',
            'datos': {'$push': {'total': '$total'}}
        }},
        {'$project': {
            'entidad': '$_id',
            'crecimiento': {
                '$subtract': [
                    {'$arrayElemAt': ['$datos.total', 1]},
                    {'$arrayElemAt': ['$datos.total', 0]}
                ]
            }
        }},
        {'$sort': {'crecimiento': -1}},
        {'$limit': 1}
    ]))
    
    # Total nacional
    total_nacional = sum(s['total'] for s in sexo)
    
    return {
        'top_entidad_2024': top_entidad[0]['_id'] if top_entidad else 'N/A',
        'porcentaje_mujeres': pct_mujeres,
        'region_mayor_masa_salarial': region_masa[0]['_id'] if region_masa else 'N/A',
        'mayor_crecimiento_2015_2024': crecimiento[0]['entidad'] if crecimiento else 'N/A',
        'total_asegurados_nacional': total_nacional
    }


def construir_xml(resultados: dict, total_docs: int, resumen: dict) -> etree._Element:
    """Construye el árbol XML completo"""
    print('  🏗️  Construyendo XML...')
    
    raiz = etree.Element('reporte_imss')
    
    # ========== METADATOS ==========
    meta = etree.SubElement(raiz, 'metadatos')
    etree.SubElement(meta, 'titulo').text = 'Análisis de Empleo Formal en México - IMSS 1997-2026'
    etree.SubElement(meta, 'fuente').text = 'IMSS / datamx.io (CC Zero)'
    etree.SubElement(meta, 'url_dataset').text = URL_DATASET
    etree.SubElement(meta, 'fecha_generacion').text = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    etree.SubElement(meta, 'total_documentos').text = str(total_docs)
    
    # Gráficas
    graficas_el = etree.SubElement(meta, 'graficas')
    for png in sorted(glob.glob('output/graficas/*.png')):
        g = etree.SubElement(graficas_el, 'grafica')
        g.set('ruta', png)
        g.set('nombre', os.path.basename(png))
    
    # ========== RESULTADOS ==========
    res_el = etree.SubElement(raiz, 'resultados')
    
    # Pipeline 1 - Por entidad
    p = etree.SubElement(res_el, 'pipeline')
    p.set('nombre', 'por_entidad_2024')
    for d in resultados['p1'][:15]:
        el = etree.SubElement(p, 'entidad')
        el.set('nombre', d['_id'])
        el.set('total', str(d['total']))
    
    # Pipeline 2 - Evolución temporal
    p = etree.SubElement(res_el, 'pipeline')
    p.set('nombre', 'evolucion_temporal')
    for d in resultados['p2']:
        el = etree.SubElement(p, 'periodo')
        el.set('anio', str(d['_id']['anio']))
        el.set('mes', str(d['_id']['mes']))
        el.set('total', str(d['total']))
    
    # Pipeline 3 - Por sexo
    p = etree.SubElement(res_el, 'pipeline')
    p.set('nombre', 'por_sexo')
    for d in resultados['p3']:
        el = etree.SubElement(p, 'grupo')
        el.set('sexo', d['_id'])
        el.set('total', str(d['total']))
        el.set('promedio', f"{d['promedio']:.2f}")
    
    # Pipeline 4 - Tipo trabajador
    p = etree.SubElement(res_el, 'pipeline')
    p.set('nombre', 'tipo_trabajador_2024')
    if resultados['p4']:
        d = resultados['p4'][0]
        tipos = [
            ('permanentes_urbanos', d.get('perm_urbanos', 0)),
            ('permanentes_campo', d.get('perm_campo', 0)),
            ('eventuales_urbanos', d.get('even_urbanos', 0)),
            ('eventuales_campo', d.get('even_campo', 0))
        ]
        for cat, val in tipos:
            el = etree.SubElement(p, 'tipo')
            el.set('categoria', cat)
            el.set('total', str(val))
    
    # Pipeline 5 - Por región
    p = etree.SubElement(res_el, 'pipeline')
    p.set('nombre', 'por_region_2024')
    for d in resultados['p5']:
        el = etree.SubElement(p, 'region')
        el.set('nombre', d['_id'])
        el.set('total', str(d['total']))
        el.set('masa_salarial', f"{d['masa_salarial']:.2f}")
    
    # Pipeline 6 - Top crecimiento
    p = etree.SubElement(res_el, 'pipeline')
    p.set('nombre', 'top_crecimiento_2015_2024')
    for d in resultados['p6'][:5]:
        el = etree.SubElement(p, 'entidad')
        el.set('nombre', d['entidad'])
        el.set('crecimiento', str(d['crecimiento_abs']))
    
    # ========== RESUMEN EJECUTIVO ==========
    resumen_el = etree.SubElement(raiz, 'resumen_ejecutivo')
    etree.SubElement(resumen_el, 'top_entidad_2024').text = resumen['top_entidad_2024']
    etree.SubElement(resumen_el, 'porcentaje_mujeres').text = f"{resumen['porcentaje_mujeres']:.2f}"
    etree.SubElement(resumen_el, 'region_mayor_masa_salarial').text = resumen['region_mayor_masa_salarial']
    etree.SubElement(resumen_el, 'mayor_crecimiento_2015_2024').text = resumen['mayor_crecimiento_2015_2024']
    etree.SubElement(resumen_el, 'total_asegurados_nacional').text = str(resumen['total_asegurados_nacional'])
    
    return raiz


def guardar_xml(raiz, ruta):
    """Guarda el XML en un archivo"""
    tree = etree.ElementTree(raiz)
    etree.indent(tree, space='  ')
    with open(ruta, 'wb') as f:
        tree.write(f, xml_declaration=True, encoding='UTF-8', pretty_print=True)
    print(f'  💾 XML guardado: {ruta}')
    print(f'  📏 Tamaño: {os.path.getsize(ruta):,} bytes')


def validar_xml(ruta_xml, ruta_xsd):
    """Valida el XML contra el esquema XSD"""
    try:
        schema = etree.XMLSchema(etree.parse(ruta_xsd))
        xml_doc = etree.parse(ruta_xml)
        
        if schema.validate(xml_doc):
            print('  ✅ XML válido según el esquema XSD')
            return True
        else:
            print('  ❌ ERRORES DE VALIDACIÓN:')
            for error in schema.error_log:
                print(f'     {error.message}')
            return False
    except Exception as e:
        print(f'  ⚠️ No se pudo validar: {e}')
        return False


if __name__ == '__main__':
    print('\n' + '='*55)
    print('📄 EXPORTACIÓN DE RESULTADOS A XML')
    print('='*55 + '\n')
    
    # Conectar a Atlas
    col = conectar_atlas()
    total_docs = col.count_documents({})
    print(f'📊 Total documentos en MongoDB Atlas: {total_docs:,}')
    
    # Ejecutar pipelines
    resultados = ejecutar_pipelines(col)
    
    # Calcular resumen ejecutivo
    resumen = calcular_resumen_ejecutivo(col)
    
    # Construir XML
    raiz = construir_xml(resultados, total_docs, resumen)
    
    # Guardar XML
    os.makedirs('output', exist_ok=True)
    guardar_xml(raiz, OUTPUT_XML)
    
    # Validar XML
    validar_xml(OUTPUT_XML, XSD_PATH)
    
    print('\n' + '='*55)
    print('✅ EXPORTACIÓN XML COMPLETADA')
    print('='*55)
    
    # Mostrar resumen
    print('\n📋 RESUMEN EJECUTIVO:')
    print(f'   🏆 Entidad con más asegurados (2024): {resumen["top_entidad_2024"]}')
    print(f'   👩 Porcentaje de mujeres: {resumen["porcentaje_mujeres"]:.2f}%')
    print(f'   💰 Región con mayor masa salarial: {resumen["region_mayor_masa_salarial"]}')
    print(f'   📈 Mayor crecimiento 2015-2024: {resumen["mayor_crecimiento_2015_2024"]}')
    print(f'   🇲🇽 Total nacional asegurados: {resumen["total_asegurados_nacional"]:,.0f}')