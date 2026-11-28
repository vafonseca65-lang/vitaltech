"""Servidor web VitalTech para Render y ejecución local."""
import os
# Limitar paralelismo numérico en instancias pequeñas.
for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[variable] = '1'

import asyncio
import json
import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from analizar_vibracion_vt import analizar_vibracion_vt

MAX_BYTES = 4_000_000
PUBLIC = Path(__file__).resolve().parent / 'public'
app = FastAPI(title='VitalTech Python', docs_url=None, redoc_url=None, openapi_url=None)
# Un análisis simultáneo por proceso para reducir consumo de RAM y CPU.
analisis_en_curso = asyncio.Semaphore(1)


def responder(codigo, objeto):
    return JSONResponse(objeto, status_code=codigo, headers={'Cache-Control': 'no-store'})


def error(codigo, mensaje):
    return responder(codigo, {'status': 'error', 'message': mensaje})


@app.get('/estado')
def estado():
    return responder(200, {'status': 'success', 'motor': 'Python', 'estado': 'running'})


@app.post('/analizar')
async def analizar(request: Request):
    """Recibe JSON desde JavaScript, llama al analizador y devuelve JSON."""
    if request.headers.get('content-type', '').split(';')[0].strip().lower() != 'application/json':
        return error(415, 'Se requiere JSON.')
    try:
        longitud = int(request.headers.get('content-length', '0'))
        if longitud < 0 or longitud > MAX_BYTES:
            return error(413, 'Tamaño de solicitud inválido.')
    except ValueError:
        return error(400, 'Longitud de solicitud inválida.')
    if analisis_en_curso.locked():
        return error(429, 'Servidor ocupado. Intenta nuevamente en unos segundos.')
    async with analisis_en_curso:
        try:
            cuerpo = bytearray()
            async for bloque in request.stream():
                if len(cuerpo) + len(bloque) > MAX_BYTES:
                    return error(413, 'Solicitud demasiado grande.')
                cuerpo.extend(bloque)
            datos = json.loads(cuerpo)
            if not isinstance(datos, dict):
                raise ValueError('Se requiere un objeto JSON.')
            if not all(k in datos for k in ('referencia', 'evaluacion', 'fs')):
                raise ValueError('Se requieren referencia, evaluacion y fs.')
            # Aquí se LLAMA a la función principal del proyecto.
            resultado = await run_in_threadpool(
                analizar_vibracion_vt, datos['referencia'], datos['evaluacion'], datos['fs']
            )
            return responder(200, {'status': 'success', 'data': resultado})
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            return error(422, str(exc)[:250])
        except Exception:
            logging.exception('Error de análisis')
            return error(500, 'No se pudo completar el análisis. Intenta nuevamente.')


# Las rutas de la API se declaran ANTES de servir la página y sus recursos.
# Solo se publica public/, nunca los archivos fuente ni la configuración.
app.mount('/', StaticFiles(directory=PUBLIC, html=True), name='public')

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0' if 'RENDER' in os.environ else '127.0.0.1',
                port=int(os.environ.get('PORT', '5050')))
