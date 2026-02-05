# 🖼️ Image Compressor API (CDsoft)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

API REST para comprimir imágenes manteniendo la mejor calidad posible. Desarrollada con **FastAPI** y **Pillow**.

## 📋 Características

- ✅ **3 modos de compresión**: Lossless, Balanced, Aggressive
- ✅ **Múltiples formatos**: JPEG, PNG, WebP, GIF (entrada)
- ✅ **Conversión de formatos**: Salida en JPEG, PNG o WebP
- ✅ **Redimensionamiento opcional**: Limita dimensiones máximas
- ✅ **Frontend incluido**: Interfaz web para probar la API
- ✅ **Documentación automática**: Swagger UI en `/docs`

## 🚀 Instalación y uso

### 1. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 2. Iniciar el servidor

```bash
# Opción 1: Directamente con Python
python main.py

# Opción 2: Con uvicorn (recomendado para desarrollo)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Opción 3: Para producción
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 3. Acceder a la aplicación

- **Frontend**: http://localhost:8000/static/index.html
- **Documentación API**: http://localhost:8000/docs
- **API base**: http://localhost:8000

## 📡 Endpoints

### POST `/compress`
Comprime una imagen subida.

**Parámetros:**
| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `file` | File | Imagen a comprimir (requerido) |
| `mode` | string | `lossless`, `balanced` (default), `aggressive` |
| `output_format` | string | `JPEG`, `PNG`, `WEBP` (opcional) |
| `max_width` | int | Ancho máximo en píxeles (opcional) |
| `return_file` | bool | `true` devuelve archivo, `false` solo métricas |

**Ejemplo con curl:**
```bash
curl -X POST "http://localhost:8000/compress" \
     -F "file=@foto.jpg" \
     -F "mode=balanced" \
     -F "max_width=1920" \
     --output foto_comprimida.jpg
```

**Ejemplo con Python (requests):**
```python
import requests

with open('foto.jpg', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/compress',
        files={'file': f},
        data={'mode': 'balanced', 'max_width': 1920}
    )

# Guardar resultado
with open('foto_comprimida.jpg', 'wb') as f:
    f.write(response.content)

# Ver métricas
print(f"Reducción: {response.headers['X-Reduction-Percent']}%")
```

### POST `/analyze`
Analiza una imagen sin comprimirla.

```bash
curl -X POST "http://localhost:8000/analyze" \
     -F "file=@foto.jpg"
```

**Respuesta:**
```json
{
    "format": "JPEG",
    "mode": "RGB",
    "width": 1920,
    "height": 1080,
    "size_bytes": 2457600
}
```

### GET `/formats`
Obtiene formatos soportados y modos de compresión.

```bash
curl "http://localhost:8000/formats"
```

## 🔧 Modos de compresión explicados

### Lossless (Sin pérdida)
- **Mejor para**: PNG, logos, gráficos con texto
- **Calidad**: 100% (sin pérdida)
- **Reducción**: 10-30%
- **Detalles**: Usa optimización de PNG o WebP lossless

### Balanced (Equilibrado) ⭐ Recomendado
- **Mejor para**: Fotografías, uso general
- **Calidad**: 85% (imperceptible al ojo humano)
- **Reducción**: 40-70%
- **Detalles**: JPEG progresivo con optimización

### Aggressive (Agresivo)
- **Mejor para**: Thumbnails, previews, iconos
- **Calidad**: 60% (algo de pérdida visible)
- **Reducción**: 60-85%
- **Detalles**: Máxima compresión, reduce paleta de colores en PNG

## 📁 Estructura del proyecto

```
image-compressor-api/
├── main.py              # API FastAPI (endpoints)
├── compressor.py        # Lógica de compresión
├── requirements.txt     # Dependencias
├── README.md           # Este archivo
└── static/             # Frontend HTML
    └── index.html
```

## 💡 Casos de uso

### 1. Optimizar imágenes de usuario en una app
```python
# Subida de avatar
response = requests.post(
    'http://localhost:8000/compress',
    files={'file': avatar_file},
    data={
        'mode': 'balanced',
        'max_width': 500,  # Avatar pequeño
        'output_format': 'WEBP'  # Mejor compresión
    }
)
```

### 2. Procesamiento batch de fotos
```python
import os
import requests

for filename in os.listdir('fotos/'):
    if filename.endswith(('.jpg', '.png')):
        with open(f'fotos/{filename}', 'rb') as f:
            response = requests.post(
                'http://localhost:8000/compress',
                files={'file': f},
                data={'mode': 'balanced', 'max_width': 1920}
            )
        with open(f'comprimidas/{filename}', 'wb') as out:
            out.write(response.content)
        print(f"{filename}: {response.headers['X-Reduction-Percent']}% reducido")
```

### 3. Como microservicio en Docker
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 🔒 Límites y seguridad

- Tamaño máximo de archivo: **10MB**
- Formatos soportados: JPEG, PNG, WebP, GIF
- CORS habilitado para todos los orígenes (ajustar en producción)

## 📚 Aprendizaje: Conceptos clave

### ¿Por qué FastAPI?
- **Rápido**: Basado en Starlette y Pydantic
- **Automático**: Genera documentación OpenAPI/Swagger
- **Tipado**: Usa type hints de Python
- **Async**: Soporte nativo para operaciones asíncronas

### ¿Cómo funciona la compresión?
1. **Lectura**: La imagen se recibe como bytes
2. **Decodificación**: Pillow abre la imagen en memoria
3. **Procesamiento**: Se aplica compresión según el modo
4. **Codificación**: Se guarda en el formato deseado
5. **Respuesta**: Se envía como archivo descargable

### Formatos de imagen
| Formato | Transparencia | Compresión | Mejor uso |
|---------|--------------|------------|-----------|
| JPEG | ❌ No | Con pérdida | Fotografías |
| PNG | ✅ Sí | Sin pérdida | Logos, gráficos |
| WebP | ✅ Sí | Ambas | Web moderna |

## 🛠️ Extender la API

### Agregar watermark
```python
# En compressor.py
def add_watermark(image, text="Mi Marca"):
    from PIL import ImageDraw, ImageFont
    draw = ImageDraw.Draw(image)
    # ... código del watermark
    return image
```

### Agregar compresión AVIF
```python
# Instalar: pip install pillow-avif-plugin
from pillow_avif import AvifImagePlugin

# En compress_image:
elif output_format == 'AVIF':
    save_kwargs = {'quality': quality}
```

## 📞 Soporte

¿Preguntas o problemas? Revisa:
1. Documentación en `/docs` del servidor
2. Logs del servidor para errores detallados
3. Código comentado en `compressor.py` y `main.py`

---

**Hecho con ❤️ usando FastAPI + Pillow**
