"""
API de Compresión de Imágenes con FastAPI.

Este archivo define los endpoints de la API para comprimir imágenes.
FastAPI genera automáticamente documentación en /docs
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Form
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from compressor import compress_image, CompressionMode, get_image_info
import io


# Creamos la aplicación FastAPI
# title: Nombre que aparece en la documentación
# description: Descripción de lo que hace la API
app = FastAPI(
    title="Image Compressor API",
    description="API para comprimir imágenes manteniendo la mejor calidad posible",
    version="1.0.0"
)

# Configuramos CORS para permitir peticiones desde cualquier origen
# Esto es necesario si quieres usar la API desde un frontend en otro dominio
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite todos los orígenes (en producción, especifica los dominios)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Servimos archivos estáticos (el frontend HTML)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    """
    Endpoint raíz que redirige al frontend.
    """
    return {
        "message": "Image Compressor API",
        "docs": "/docs",  # Documentación automática de FastAPI
        "frontend": "/static/index.html"
    }


@app.post("/compress")
async def compress_image_endpoint(
    # El archivo se recibe como UploadFile
    file: UploadFile = File(..., description="Imagen a comprimir (JPG, PNG, WebP)"),
    
    # Parámetros opcionales con valores por defecto
    mode: CompressionMode = Form(
        CompressionMode.BALANCED,
        description="Modo de compresión: lossless, balanced, aggressive"
    ),
    
    output_format: str = Form(
        None,
        description="Formato de salida: JPEG, PNG, WEBP (opcional, mantiene el original)"
    ),
    
    max_width: int = Form(
        None,
        description="Ancho máximo en píxeles (opcional, mantiene proporción)"
    ),
    
    return_file: bool = Form(
        True,
        description="Si es True, devuelve el archivo. Si es False, devuelve solo métricas."
    )
):
    """
    **Comprime una imagen subida.**
    
    Este endpoint recibe una imagen y la comprime según los parámetros especificados.
    
    **Modos de compresión:**
    - `lossless`: Sin pérdida de calidad (mejor para PNG)
    - `balanced`: Equilibrio entre calidad y tamaño (recomendado)
    - `aggressive`: Máxima compresión (más pequeña, algo de pérdida)
    
    **Ejemplo de uso con curl:**
    ```bash
    curl -X POST "http://localhost:8000/compress" \\
         -F "file=@mi_imagen.jpg" \\
         -F "mode=balanced" \\
         -F "max_width=1920" \\
         --output imagen_comprimida.jpg
    ```
    """
    
    # Validamos que se haya subido un archivo
    if not file:
        raise HTTPException(status_code=400, detail="No se proporcionó ningún archivo")
    
    # Validamos el tipo de archivo
    allowed_types = ['image/jpeg', 'image/png', 'image/webp', 'image/jpg', 'image/gif']
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400, 
            detail=f"Tipo de archivo no soportado: {file.content_type}. "
                   f"Use: JPEG, PNG, WebP o GIF"
        )
    
    try:
        # Leemos el contenido del archivo subido
        contents = await file.read()
        
        # Validamos tamaño máximo (10MB)
        max_size = 10 * 1024 * 1024  # 10MB en bytes
        if len(contents) > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"Archivo demasiado grande. Máximo: 10MB"
            )
        
        # Comprimimos la imagen usando nuestra función del módulo compressor
        result = compress_image(
            image_bytes=contents,
            mode=mode,
            output_format=output_format,
            max_dimension=max_width
        )
        
        # Si solo quieren métricas, devolvemos JSON
        if not return_file:
            return JSONResponse(content=result.to_dict())
        
        # Preparamos la respuesta con el archivo comprimido
        # StreamingResponse permite enviar archivos grandes sin cargarlos completamente en memoria
        return StreamingResponse(
            io.BytesIO(result.data),
            media_type=f"image/{result.format_used.lower()}",
            headers={
                # Headers personalizados con información de la compresión
                "X-Original-Size": str(result.original_size),
                "X-Compressed-Size": str(result.compressed_size),
                "X-Reduction-Percent": str(round(result.reduction_percent, 2)),
                "X-Quality": str(result.quality),
                "Content-Disposition": f'attachment; filename="compressed_{file.filename}"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al procesar la imagen: {str(e)}")


@app.post("/analyze")
async def analyze_image(file: UploadFile = File(...)):
    """
    **Analiza una imagen sin comprimirla.**
    
    Devuelve información sobre dimensiones, formato y tamaño.
    Útil para decidir qué parámetros de compresión usar.
    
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
    """
    if not file:
        raise HTTPException(status_code=400, detail="No se proporcionó ningún archivo")
    
    try:
        contents = await file.read()
        info = get_image_info(contents)
        return info
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al analizar la imagen: {str(e)}")


@app.get("/formats")
async def get_supported_formats():
    """
    **Devuelve los formatos soportados y modos de compresión.**
    """
    return {
        "input_formats": ["JPEG", "PNG", "WebP", "GIF"],
        "output_formats": ["JPEG", "PNG", "WebP"],
        "compression_modes": [
            {
                "name": "lossless",
                "description": "Sin pérdida de calidad, reducción moderada",
                "best_for": "PNG, gráficos, logos"
            },
            {
                "name": "balanced",
                "description": "Equilibrio calidad/tamaño, reducción buena",
                "best_for": "Fotografías, uso general (recomendado)"
            },
            {
                "name": "aggressive",
                "description": "Máxima compresión, algo de pérdida visible",
                "best_for": "Miniaturas, previews, cuando el tamaño es crítico"
            }
        ]
    }


# Este bloque solo se ejecuta si corremos el archivo directamente
# En producción usaríamos: uvicorn main:app --host 0.0.0.0 --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
