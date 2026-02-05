"""
Módulo de compresión de imágenes.
Contiene la lógica para comprimir diferentes formatos de imagen.
"""

from PIL import Image
import io
from enum import Enum
from typing import Tuple


class CompressionMode(str, Enum):
    """
    Modos de compresión disponibles.
    
    - LOSSLESS: Sin pérdida de calidad (ideal para PNG, WebP lossless)
    - BALANCED: Equilibrio entre calidad y tamaño (recomendado)
    - AGGRESSIVE: Máxima compresión, algo de pérdida visible
    """
    LOSSLESS = "lossless"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"


class CompressionResult:
    """
    Clase que almacena el resultado de la compresión.
    """
    def __init__(self, data: bytes, original_size: int, compressed_size: int, 
                 format_used: str, quality: int):
        self.data = data                          # Bytes de la imagen comprimida
        self.original_size = original_size        # Tamaño original en bytes
        self.compressed_size = compressed_size    # Tamaño final en bytes
        self.format_used = format_used            # Formato usado (JPEG, PNG, WebP)
        self.quality = quality                    # Nivel de calidad aplicado
        
    @property
    def reduction_percent(self) -> float:
        """Calcula el porcentaje de reducción de tamaño."""
        if self.original_size == 0:
            return 0.0
        return ((self.original_size - self.compressed_size) / self.original_size) * 100
    
    def to_dict(self) -> dict:
        """Convierte el resultado a diccionario para la API."""
        return {
            "original_size_bytes": self.original_size,
            "compressed_size_bytes": self.compressed_size,
            "reduction_percent": round(self.reduction_percent, 2),
            "format_used": self.format_used,
            "quality_applied": self.quality
        }


def compress_image(
    image_bytes: bytes,
    mode: CompressionMode = CompressionMode.BALANCED,
    output_format: str = None,
    max_dimension: int = None
) -> CompressionResult:
    """
    Comprime una imagen según el modo especificado.
    
    Args:
        image_bytes: La imagen en formato bytes
        mode: Modo de compresión (lossless, balanced, aggressive)
        output_format: Formato de salida deseado ('JPEG', 'PNG', 'WEBP')
                      Si es None, mantiene el formato original
        max_dimension: Redimensionar si el lado más grande supera este valor
    
    Returns:
        CompressionResult con la imagen comprimida y métricas
    """
    
    # Guardamos el tamaño original
    original_size = len(image_bytes)
    
    # Abrimos la imagen desde bytes usando Pillow
    # io.BytesIO permite tratar los bytes como un archivo
    image = Image.open(io.BytesIO(image_bytes))
    
    # Detectamos el formato original
    original_format = image.format if image.format else "JPEG"
    
    # Si no se especifica formato de salida, usamos el original
    if output_format is None:
        output_format = original_format
    else:
        output_format = output_format.upper()
    
    # Convertimos a RGB si es necesario (para JPEG/WebP que no soportan transparencia)
    if output_format in ['JPEG', 'JPG'] and image.mode in ('RGBA', 'LA', 'P'):
        # Creamos fondo blanco para imágenes con transparencia
        background = Image.new('RGB', image.size, (255, 255, 255))
        if image.mode == 'P':
            image = image.convert('RGBA')
        if image.mode in ('RGBA', 'LA'):
            background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
            image = background
    
    # Redimensionamos si es necesario (mantiene proporción)
    if max_dimension and max(image.size) > max_dimension:
        # Calculamos el nuevo tamaño manteniendo la relación de aspecto
        ratio = max_dimension / max(image.size)
        new_size = tuple(int(dim * ratio) for dim in image.size)
        image = image.resize(new_size, Image.Resampling.LANCZOS)
    
    # Configuramos parámetros según el modo de compresión
    save_kwargs = {}
    quality = 95
    
    if mode == CompressionMode.LOSSLESS:
        # Compresión sin pérdida
        if output_format == 'PNG':
            save_kwargs = {'optimize': True}
        elif output_format == 'WEBP':
            save_kwargs = {'lossless': True, 'quality': 100}
        elif output_format in ['JPEG', 'JPG']:
            # JPEG siempre tiene pérdida, usamos calidad máxima
            quality = 95
            save_kwargs = {'quality': quality, 'optimize': True}
            
    elif mode == CompressionMode.BALANCED:
        # Equilibrio calidad/tamaño (recomendado)
        quality = 85
        if output_format in ['JPEG', 'JPG']:
            save_kwargs = {'quality': quality, 'optimize': True, 'progressive': True}
        elif output_format == 'PNG':
            save_kwargs = {'optimize': True}
        elif output_format == 'WEBP':
            save_kwargs = {'quality': quality, 'method': 6}
            
    elif mode == CompressionMode.AGGRESSIVE:
        # Máxima compresión
        quality = 60
        if output_format in ['JPEG', 'JPG']:
            save_kwargs = {'quality': quality, 'optimize': True}
        elif output_format == 'PNG':
            # Convertimos a paleta de colores para reducir tamaño
            if image.mode != 'P':
                image = image.quantize(colors=256)
            save_kwargs = {'optimize': True}
        elif output_format == 'WEBP':
            save_kwargs = {'quality': quality}
    
    # Guardamos la imagen comprimida en memoria
    output_buffer = io.BytesIO()
    image.save(output_buffer, format=output_format, **save_kwargs)
    compressed_bytes = output_buffer.getvalue()
    
    # Si la compresión no redujo el tamaño, devolvemos la original
    if len(compressed_bytes) >= original_size and mode != CompressionMode.AGGRESSIVE:
        compressed_bytes = image_bytes
        compressed_size = original_size
    else:
        compressed_size = len(compressed_bytes)
    
    return CompressionResult(
        data=compressed_bytes,
        original_size=original_size,
        compressed_size=compressed_size,
        format_used=output_format,
        quality=quality
    )


def get_image_info(image_bytes: bytes) -> dict:
    """
    Obtiene información de una imagen sin comprimirla.
    Útil para conocer las dimensiones y formato antes de procesar.
    """
    image = Image.open(io.BytesIO(image_bytes))
    return {
        "format": image.format,
        "mode": image.mode,
        "width": image.width,
        "height": image.height,
        "size_bytes": len(image_bytes)
    }
