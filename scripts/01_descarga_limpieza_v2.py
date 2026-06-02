# scripts/01_descarga_limpieza_v2.py
# Script alternativo con datos de muestra para continuar la práctica

import pandas as pd
import os
import random
from datetime import datetime, timedelta

CSV_LIMPIO = 'data/imss_asegurados_limpio.csv'

def generar_datos_muestra():
    """Genera datos de muestra para continuar con la práctica"""
    
    print('Generando datos de muestra para la práctica...')
    
    entidades = [
        'Ciudad De Mexico', 'Jalisco', 'Nuevo Leon', 'Estado De Mexico',
        'Guanajuato', 'Puebla', 'Baja California', 'Coahuila',
        'Veracruz', 'Tamaulipas', 'Chihuahua', 'Sonora'
    ]
    
    sexos = ['Hombre', 'Mujer']
    regiones = ['Centro', 'Norte', 'Sur-Sureste']
    
    sectores = ['1', '2', '3', '4', '5', '6']
    
    datos = []
    
    # Generar datos desde 1997 hasta 2026
    start_date = datetime(1997, 8, 1)
    end_date = datetime(2026, 1, 1)
    
    current_date = start_date
    registros = 0
    
    while current_date <= end_date:
        periodo = current_date.strftime('%Y-%m')
        anio = current_date.year
        mes = current_date.month
        
        for entidad in entidades:
            for sexo in sexos:
                for sector in sectores:
                    # Generar valores realistas
                    base_asegurados = random.randint(50000, 500000)
                    if anio >= 2020:
                        base_asegurados = int(base_asegurados * 1.1)  # crecimiento
                    
                    total_asegurados = base_asegurados
                    permanentes_urbanos = int(total_asegurados * 0.6)
                    permanentes_campo = int(total_asegurados * 0.1)
                    eventuales_urbanos = int(total_asegurados * 0.2)
                    eventuales_campo = int(total_asegurados * 0.1)
                    
                    masa_salarial = total_asegurados * random.uniform(8000, 15000)
                    
                    # Asignar región
                    if entidad in ['Ciudad De Mexico', 'Jalisco', 'Estado De Mexico', 'Guanajuato', 'Puebla']:
                        region = 'Centro'
                    elif entidad in ['Baja California', 'Coahuila', 'Chihuahua', 'Sonora', 'Tamaulipas']:
                        region = 'Norte'
                    else:
                        region = 'Sur-Sureste'
                    
                    datos.append({
                        'periodo': periodo,
                        'entidad': entidad,
                        'sexo': sexo,
                        'sector_1': sector,
                        'total_asegurados': total_asegurados,
                        'masa_salarial_total': masa_salarial,
                        'permanentes_urbanos': permanentes_urbanos,
                        'permanentes_campo': permanentes_campo,
                        'eventuales_urbanos': eventuales_urbanos,
                        'eventuales_campo': eventuales_campo,
                        'anio': anio,
                        'mes': mes,
                        'region': region
                    })
                    registros += 1
        
        # Avanzar al siguiente mes
        if mes == 12:
            current_date = current_date.replace(year=anio + 1, month=1)
        else:
            current_date = current_date.replace(month=mes + 1)
        
        if registros % 5000 == 0:
            print(f'  Generados {registros:,} registros...')
    
    df = pd.DataFrame(datos)
    print(f'\n✅ Datos generados: {len(df):,} registros')
    print(f'   Años: {df["anio"].min()} - {df["anio"].max()}')
    print(f'   Entidades: {df["entidad"].nunique()}')
    print(f'   Regiones: {df["region"].unique()}')
    
    return df


if __name__ == '__main__':
    print('='*55)
    print('SCRIPT ALTERNATIVO - Generación de datos de muestra')
    print('='*55)
    
    df_limpio = generar_datos_muestra()
    df_limpio.to_csv(CSV_LIMPIO, index=False, encoding='utf-8')
    print(f'\n✅ Dataset guardado en: {CSV_LIMPIO}')
    print(f'   Tamaño del archivo: {os.path.getsize(CSV_LIMPIO) / 1024 / 1024:.1f} MB')
    print('\n¡Datos generados correctamente! Puedes continuar con la práctica.')