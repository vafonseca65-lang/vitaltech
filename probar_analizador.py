from pathlib import Path
import json
import numpy as np
from analizar_vibracion_vt import analizar_vibracion_vt

base = Path(__file__).resolve().parent / 'public' / 'ejemplos'
ref = np.loadtxt(base/'referencia.csv', delimiter=',', skiprows=1, ndmin=2)[:, -1].tolist()
eval_ = np.loadtxt(base/'senal_anomala.csv', delimiter=',', skiprows=1, ndmin=2)[:, -1].tolist()
normal = analizar_vibracion_vt(ref, ref, 1024)
alterada = analizar_vibracion_vt(ref, eval_, 1024)
for nombre, datos in [('Normal', normal), ('Alterada', alterada)]:
    print(f"{nombre}: {datos['porcentaje_anomalo']:.3f}% anomalías, {datos['ventanas_analizadas']} ventanas, RMS evaluación {datos['rms_evaluacion']:.3f}")
    assert len(datos['tiempo']) == len(datos['senal_evaluada']) == len(datos['senal_referencia'])
    assert len(datos['frecuencias']) == len(datos['psd_ref_db']) == len(datos['psd_eval_db'])
    assert len(datos['tiempo_ventanas']) == len(datos['puntaje_anomalia']) == len(datos['alertas'])
    assert all(a == int(s > datos['umbral_modelo']) for a,s in zip(datos['alertas'], datos['puntaje_anomalia']))
    json.dumps(datos, allow_nan=False)
assert alterada['porcentaje_anomalo'] > normal['porcentaje_anomalo']
try:
    analizar_vibracion_vt(ref[:16], eval_[:16], 1024)
except ValueError:
    print('Validación de entradas cortas: OK')
else:
    raise AssertionError('Se aceptó una señal demasiado corta')
print('Prueba completada correctamente.')
