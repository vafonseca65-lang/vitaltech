# VitalTech Mantenimiento — Python en Render

Versión independiente del laboratorio de vibraciones para publicar mediante GitHub y Render. Conserva el sitio informativo de VitalTech y el algoritmo Python original (Butterworth, FFT, Welch, RMS e Isolation Forest). No necesita PHP, XAMPP, MATLAB ni MySQL. No incluye el módulo de gestión de clientes, estadísticas de MySQL o MATLAB. Esta versión es un prototipo académico; no certifica averías ni seguridad de equipos biomédicos.

## 1. GitHub

1. Descomprime el ZIP. Entra en `VitalTech_Render`.
2. En https://github.com/new crea un repositorio, por ejemplo `vitaltech-python` (puede ser privado).
3. En el repositorio, selecciona **Add file > Upload files** (en un repositorio vacío, usa el enlace de subida de archivos existentes).
4. Arrastra **el contenido** de `VitalTech_Render`, incluidos `public/`, `requirements.txt`, `render.yaml`, `.python-version`, `.gitignore`, `servidor_python.py`, `analizar_vibracion_vt.py`, `probar_analizador.py` y este README. No subas el ZIP ni únicamente el HTML. Comprueba que `requirements.txt` y `servidor_python.py` quedan en la raíz del repositorio, no dentro de otra carpeta. Si el navegador omite los archivos que comienzan por punto, créalos desde GitHub mediante Add file > Create new file; `.python-version` debe contener `3.13.5` y un salto de línea. Guarda con Commit changes.

## 2. Render (un único servicio web)

1. Inicia sesión en https://dashboard.render.com/ y selecciona **New > Web Service**.
2. Conecta tu cuenta GitHub y selecciona el repositorio. Si es privado, autoriza el acceso al repositorio desde Render.
3. Configura:

| Campo | Valor |
| --- | --- |
| Name | vitaltech-python (o cualquier nombre disponible) |
| Language / Runtime | Python 3 |
| Branch | main (o la rama donde subiste los archivos) |
| Root Directory | dejar vacío si subiste el contenido a la raíz |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn servidor_python:app --host 0.0.0.0 --port $PORT --workers 1` |
| Instance Type | Free (para la demostración, si está disponible en tu cuenta) |
| Health Check Path (Advanced) | `/estado` |

Si `.python-version` no está en GitHub, configura en Environment `PYTHON_VERSION` con el valor `3.13.5`. No necesitas crear variables para credenciales ni definir PORT manualmente: Render lo asigna.

4. Pulsa **Deploy Web Service**. Revisa los registros de compilación e inicio; cuando el servicio esté disponible, Render mostrará su URL HTTPS `onrender.com`. No uses una URL inventada ni localhost para acceder desde otro computador.
5. Alternativamente puedes crear un Blueprint con el archivo `render.yaml` incluido, en lugar del procedimiento manual. No hagas ambas cosas si solo quieres un servicio.

## 3. Comprobar la publicación

- Abre la URL que Render proporciona. Debe aparecer VitalTech.
- Añade `/estado` a esa URL: debe devolver `{"status":"success","motor":"Python","estado":"running"}`.
- Regresa a la página, abre **Laboratorio Python**, pulsa **Cargar ejemplo simulado** y **Analizar con Python**. Se esperan 63 ventanas, 34.921 % de anomalías, RMS de referencia 0.723 y de evaluación 0.928 aproximadamente.
- También puedes cargar los CSV de `public/ejemplos` manualmente, a 1024 Hz. Los archivos se leen en el navegador; los valores numéricos se envían al servidor y no se guardan como archivos ni en una base de datos.
- Las tres gráficas usan Chart.js por CDN; la tipografía, los iconos, el mapa y el video también pueden necesitar acceso a sus proveedores externos.

El plan gratuito de Render puede suspenderse tras un período sin solicitudes. La primera visita posterior puede tardar mientras se reactiva. La aplicación no necesita que tu computador esté encendido una vez publicada.

## 4. Probar en tu computador (opcional)

Desde CMD, abre la carpeta VitalTech_Render. Se recomienda Python 3.13 para estas versiones fijadas. Si tienes instalado Python 3.15, instala también Python 3.13 si quieres probar este entorno localmente, sin desinstalar el anterior.

```cmd
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe probar_analizador.py
.venv\Scripts\python.exe servidor_python.py
```

En Chrome abre `http://127.0.0.1:5050/`. Para detener, Ctrl+C. En modo local el servidor escucha en 127.0.0.1; Render lo inicia en 0.0.0.0 mediante el comando de despliegue. Si el puerto 5050 está ocupado, detén el servidor antiguo o inicia con `set PORT=5051` y abre ese puerto.

## 5. Archivos y funcionamiento

- `analizar_vibracion_vt.py`: algoritmo original, sin modificaciones.
- `servidor_python.py`: aplicación FastAPI; sirve la página y define GET `/estado` y POST `/analizar`. La llamada a la función está dentro de `analizar()`, mediante `run_in_threadpool(analizar_vibracion_vt, ...)`.
- `probar_analizador.py`: prueba de la función con señales sintéticas originales. Se ajustó la ubicación de CSV.
- `public/index.html`: secciones informativas de VitalTech y laboratorio Python.
- `public/diagnostico-python.js`: lee los CSV, envía datos JSON a `/analizar` y muestra resultados con Chart.js.
- `public/diagnostico-laboratorios.css` y `public/templatemo-parallax-starter.css`: diseño.
- `public/templatemo-parallax-script.js`: navegación y efectos.
- `public/images/`, `public/ejemplos/`: imágenes y datos sintéticos de demostración.
- `requirements.txt`, `.python-version`, `render.yaml`: instalación y configuración de despliegue.

Flujo: CSV → navegador/JavaScript → POST /analizar → Python/FastAPI → función de análisis → respuesta JSON → gráficas Chart.js.

## 6. Alcance y seguridad

Esta aplicación pública es de demostración y no requiere inicio de sesión. Se limita el tamaño de petición a 4 MB y se admite un análisis a la vez por proceso, pero no constituye protección completa contra abuso. Usa únicamente datos sintéticos o no sensibles. No subas tokens, certificados, configuraciones privadas, bases de datos de clientes ni archivos personales al repositorio. No se incluyen en este ZIP. Los archivos del sitio se sirven exclusivamente desde `public/`.

Probado localmente con Python 3.13.5 y las versiones declaradas: algoritmo, API, validación de peticiones y disponibilidad de recursos. El despliegue real requiere tu cuenta GitHub y Render.

Plantilla visual original: TemplateMo 612 Parallax Starter (se conservan sus atribuciones en los archivos CSS y JS).
