"""Analizador de vibraciones de VitalTech: traducción del algoritmo MATLAB."""
import math
import numpy as np
from scipy import signal
from sklearn.ensemble import IsolationForest


def _caracteristicas(x: np.ndarray, fs: float, win: int):
    """Seis características por ventana, con 50 % de solapamiento."""
    eps = np.finfo(float).eps
    hop = win // 2
    segmentos = np.lib.stride_tricks.sliding_window_view(x, win)[::hop]
    ventana = signal.windows.hann(win, sym=False)
    f = np.fft.rfftfreq(win, d=1/fs)
    rms = np.sqrt(np.mean(segmentos**2, axis=1))
    cresta = np.max(np.abs(segmentos), axis=1) / np.maximum(rms, eps)
    potencia = np.abs(np.fft.rfft(segmentos * ventana, axis=1))**2
    q = potencia / np.maximum(potencia.sum(axis=1, keepdims=True), eps)
    q_seguro = np.maximum(q, eps)
    entropia = -(q_seguro * np.log(q_seguro)).sum(axis=1) / np.log(q.shape[1])
    centroide = (q * f).sum(axis=1) / (fs/2)
    energia_alta = q[:, f > fs/5].sum(axis=1)
    centrado = segmentos - segmentos.mean(axis=1, keepdims=True)
    curtosis = np.mean(centrado**4, axis=1) / np.maximum(np.mean(centrado**2, axis=1)**2, eps)
    F = np.column_stack((np.log10(rms+eps), cresta, entropia, centroide, energia_alta, curtosis))
    centros = (np.arange(len(F))*hop + (win-1)/2) / fs
    return F, centros


def analizar_vibracion_vt(referencia: list[float], evaluacion: list[float], fs: float) -> dict:
    """Compara dos señales de vibración y devuelve indicadores y series para tres gráficas.

    Una anomalía indica diferencia frente a la referencia, no una avería confirmada.
    """
    if isinstance(fs, (bool, str)) or not isinstance(fs, (int, float)) or not math.isfinite(fs) or not 500 <= fs <= 20000:
        raise ValueError('La frecuencia debe estar entre 500 y 20000 Hz.')
    fs = float(fs)
    win = min(2048, max(256, 2**math.ceil(math.log2(fs/4))))
    minimo = max(4096, 16*win)
    vectores = []
    for nombre, datos in [('referencia', referencia), ('evaluacion', evaluacion)]:
        v = np.asarray(datos)
        if v.ndim != 1 or v.dtype.kind not in 'iuf' or not minimo <= v.size <= 50000:
            raise ValueError(f'La señal {nombre} requiere un vector numérico de {minimo} a 50000 muestras.')
        v = v.astype(float)
        if not np.all(np.isfinite(v)):
            raise ValueError(f'La señal {nombre} contiene valores no finitos.')
        vectores.append(v)
    x0, x1 = vectores
    if len(x0) != len(x1):
        raise ValueError('Las dos señales deben tener igual número de muestras.')
    if np.std(x0, ddof=1) < 1e-10:
        raise ValueError('La señal de referencia es prácticamente constante.')

    # 1. Quitar tendencia y filtrar: Butterworth pasa-banda, orden 4.
    # SOS es una representación numéricamente estable del mismo tipo de filtro.
    sos = signal.butter(4, [max(5, fs/200), 0.45*fs], btype='bandpass', fs=fs, output='sos')
    r = signal.sosfiltfilt(sos, signal.detrend(x0), padlen=24)
    x = signal.sosfiltfilt(sos, signal.detrend(x1), padlen=24)

    # 2. Extraer las seis características de la versión MATLAB.
    Fref, _ = _caracteristicas(r, fs, win)
    Ftest, t_test = _caracteristicas(x, fs, win)
    if len(Fref) < 20 or len(Ftest) < 20 or not np.isfinite(Fref).all() or not np.isfinite(Ftest).all():
        raise ValueError('No se obtuvieron suficientes características finitas.')

    # 3. Entrenar Isolation Forest únicamente con la referencia.
    modelo = IsolationForest(n_estimators=120, contamination=0.05, random_state=42, n_jobs=1)
    modelo.fit(Fref)
    alertas = modelo.predict(Ftest) == -1
    alertas_ref = modelo.predict(Fref) == -1
    # scikit-learn usa puntuaciones menores para valores más anómalos.
    # Invertimos signo y umbral para conservar la lectura de la gráfica MATLAB.
    score = -modelo.score_samples(Ftest)
    umbral = -float(modelo.offset_)

    # 4. Calcular densidad espectral de potencia con Welch.
    nfft = max(512, win)
    ventana = signal.windows.hann(win, sym=False)
    opciones = dict(fs=fs, window=ventana, nperseg=win, noverlap=win//2,
                    nfft=nfft, detrend=False, scaling='density')
    f, p0 = signal.welch(r, **opciones)
    _, p1 = signal.welch(x, **opciones)
    eps = np.finfo(float).eps
    idx = np.arange(0, len(x), max(1, math.ceil(len(x)/1200)))

    # 5. Interpretación descriptiva y diccionario compatible con Chart.js.
    fraccion = float(np.mean(alertas))
    if fraccion < 0.10:
        estado = 'Sin diferencias significativas detectadas'
    elif fraccion < 0.35:
        estado = 'Se detectaron ventanas con comportamiento inusual'
    else:
        estado = 'Diferencias espectrales o temporales pronunciadas'
    return {
        'estado': estado,
        'porcentaje_anomalo': 100*fraccion,
        'porcentaje_referencia': 100*float(np.mean(alertas_ref)),
        'rms_referencia': float(np.sqrt(np.mean(r**2))),
        'rms_evaluacion': float(np.sqrt(np.mean(x**2))),
        'frecuencia_muestreo': fs,
        'duracion_segundos': len(x)/fs,
        'ventanas_analizadas': int(len(alertas)),
        'umbral_modelo': umbral,
        'tiempo': (idx/fs).tolist(),
        'senal_evaluada': x[idx].tolist(),
        'senal_referencia': r[idx].tolist(),
        'frecuencias': f.tolist(),
        'psd_ref_db': (10*np.log10(p0+eps)).tolist(),
        'psd_eval_db': (10*np.log10(p1+eps)).tolist(),
        'tiempo_ventanas': t_test.tolist(),
        'puntaje_anomalia': score.tolist(),
        'alertas': alertas.astype(int).tolist(),
    }
