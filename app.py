#!/usr/bin/env python3
"""
Programa avanzado para convertir texto a voz usando ElevenLabs
Características:
- Configuración personalizable de voz
- Soporte para streaming en textos largos
- Manejo robusto de errores
- Interfaz de línea de comandos
- Múltiples formatos de salida
"""

import os
import sys
import argparse
import json
from typing import Optional, Iterator
from pathlib import Path

from elevenlabs.client import ElevenLabs
from elevenlabs import VoiceSettings


class TextToSpeechConverter:
    """Clase principal para conversión de texto a voz con ElevenLabs"""
    
    def __init__(self, api_key: str):
        """Inicializa el cliente de ElevenLabs"""
        self.client = ElevenLabs(api_key=api_key)
        self.voices_cache = None
    
    def get_available_voices(self):
        """Obtiene la lista de voces disponibles con caché"""
        if self.voices_cache is None:
            try:
                response = self.client.voices.search()
                self.voices_cache = response.voices
            except Exception as e:
                print(f"Error obteniendo voces: {e}")
                return []
        return self.voices_cache
    
    def list_voices(self):
        """Muestra las voces disponibles"""
        voices = self.get_available_voices()
        print("\nVoces disponibles:")
        print("-" * 60)
        for voice in voices[:10]:  # Mostrar primeras 10
            print(f"ID: {voice.voice_id}")
            print(f"Nombre: {voice.name}")
            print(f"Idioma: {voice.language}")
            print(f"Descripción: {voice.description[:100]}...")
            print("-" * 60)
    
    def convert_text(
        self,
        text: str,
        voice_id: str,
        output_file: str,
        model_id: str = "eleven_multilingual_v2",
        output_format: str = "mp3_44100_128",
        voice_settings: Optional[VoiceSettings] = None,
        optimize_latency: Optional[int] = None,
        use_streaming: bool = False
    ) -> bool:
        """
        Convierte texto a audio y lo guarda en un archivo
        
        Returns:
            bool: True si exitoso, False si error
        """
        try:
            print(f"Convirtiendo texto a voz...")
            print(f"Voz: {voice_id}")
            print(f"Modelo: {model_id}")
            print(f"Formato: {output_format}")
            
            # Elegir método de conversión
            if use_streaming or len(text) > 1000:
                print("Usando streaming para texto largo...")
                audio_generator = self.client.text_to_speech.stream(
                    text=text,
                    voice_id=voice_id,
                    model_id=model_id,
                    output_format=output_format,
                    voice_settings=voice_settings,
                    optimize_streaming_latency=optimize_latency
                )
            else:
                audio_generator = self.client.text_to_speech.convert(
                    text=text,
                    voice_id=voice_id,
                    model_id=model_id,
                    output_format=output_format,
                    voice_settings=voice_settings,
                    optimize_streaming_latency=optimize_latency
                )
            
            # Procesar audio
            print("Generando audio...")
            audio_bytes = b"".join(audio_generator)
            
            # Guardar archivo
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, "wb") as f:
                f.write(audio_bytes)
            
            print(f"✅ Audio guardado exitosamente: {output_path.absolute()}")
            print(f"📊 Tamaño del archivo: {len(audio_bytes)} bytes")
            
            return True
            
        except Exception as e:
            print(f"❌ Error al generar audio: {e}")
            return False
    
    def convert_with_timestamps(
        self,
        text: str,
        voice_id: str,
        output_file: str,
        model_id: str = "eleven_multilingual_v2"
    ) -> bool:
        """
        Convierte texto a audio con timestamps para sincronización
        
        Returns:
            bool: True si exitoso, False si error
        """
        try:
            print("Generando audio con timestamps...")
            
            result = self.client.text_to_speech.convert_with_timestamps(
                text=text,
                voice_id=voice_id,
                model_id=model_id
            )
            
            # Decodificar audio
            import base64
            audio_bytes = base64.b64decode(result.audio_base_64)
            
            # Guardar audio
            with open(output_file, "wb") as f:
                f.write(audio_bytes)
            
            # Guardar timestamps
            timestamps_file = output_file.replace('.mp3', '_timestamps.json')
            timestamps_data = {
                'character_start_times_seconds': result.alignment.character_start_times_seconds,
                'character_end_times_seconds': result.alignment.character_end_times_seconds
            }
            
            with open(timestamps_file, 'w') as f:
                json.dump(timestamps_data, f, indent=2)
            
            print(f"✅ Audio guardado: {output_file}")
            print(f"📝 Timestamps guardados: {timestamps_file}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error generando audio con timestamps: {e}")
            return False


def load_config(config_file: str) -> dict:
    """Carga configuración desde archivo JSON"""
    try:
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error cargando configuración: {e}")
    return {}


def main():
    """Función principal con interfaz de línea de comandos"""
    
    parser = argparse.ArgumentParser(
        description="Conversor avanzado de texto a voz con ElevenLabs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  %(prog)s --text "Hola mundo" --output hola.mp3
  %(prog)s --file texto.txt --voice JBFqnCBsd6RMkjVDRZzb --output audio.mp3
  %(prog)s --list-voices
  %(prog)s --text "Texto largo" --stream --optimize-latency 3
        """
    )
    
    # Argumentos principales
    parser.add_argument('--text', help='Texto a convertir')
    parser.add_argument('--file', help='Archivo de texto a convertir')
    parser.add_argument('--output', '-o', default='output.mp3', help='Archivo de salida')
    parser.add_argument('--api-key', help='API key de ElevenLabs (o variable ELEVENLABS_API_KEY)')
    
    # Configuración de voz
    parser.add_argument('--voice', '-v', default='JBFqnCBsd6RMkjVDRZzb', 
                       help='ID de la voz a usar')
    parser.add_argument('--model', '-m', default='eleven_multilingual_v2',
                       choices=['eleven_multilingual_v2', 'eleven_flash_v2_5', 'eleven_turbo_v2_5'],
                       help='Modelo de TTS a usar')
    parser.add_argument('--format', default='mp3_44100_128',
                       help='Formato de audio (ej: mp3_44100_128, mp3_22050_32)')
    
    # Configuración avanzada
    parser.add_argument('--stream', action='store_true', help='Usar streaming para textos largos')
    parser.add_argument('--optimize-latency', type=int, choices=[0,1,2,3,4],
                       help='Nivel de optimización de latencia (0-4)')
    parser.add_argument('--timestamps', action='store_true', 
                       help='Generar timestamps para sincronización')
    parser.add_argument('--list-voices', action='store_true', help='Listar voces disponibles')
    
    # Configuración de voz personalizada
    parser.add_argument('--stability', type=float, help='Estabilidad de la voz (0.0-1.0)')
    parser.add_argument('--similarity', type=float, help='Similitud de voz (0.0-1.0)')
    parser.add_argument('--style', type=float, help='Estilo de habla (0.0-1.0)')
    parser.add_argument('--no-speaker-boost', action='store_true', 
                       help='Desactivar speaker boost')
    
    # Configuración
    parser.add_argument('--config', default='config.json', help='Archivo de configuración')
    
    args = parser.parse_args()
    
    # Cargar configuración
    config = load_config(args.config)
    
    # Obtener API key
    api_key = args.api_key or os.getenv('ELEVENLABS_API_KEY') or config.get('api_key')
    if not api_key:
        print("❌ Error: Se requiere API key de ElevenLabs")
        print("Usa --api-key, la variable ELEVENLABS_API_KEY o configúrala en config.json")
        sys.exit(1)
    
    # Crear conversor
    converter = TextToSpeechConverter(api_key)
    
    # Listar voces si se solicita
    if args.list_voices:
        converter.list_voices()
        return
    
    # Obtener texto a convertir
    text = args.text
    if args.file:
        try:
            with open(args.file, 'r', encoding='utf-8') as f:
                text = f.read()
        except Exception as e:
            print(f"❌ Error leyendo archivo: {e}")
            sys.exit(1)
    
    if not text:
        print("❌ Error: Se requiere texto para convertir")
        parser.print_help()
        sys.exit(1)
    
    # Configurar ajustes de voz
    voice_settings = None
    if any([args.stability is not None, args.similarity is not None, 
            args.style is not None, args.no_speaker_boost]):
        voice_settings = VoiceSettings(
            stability=args.stability or 0.5,
            similarity_boost=args.similarity or 0.75,
            style=args.style or 0.0,
            use_speaker_boost=not args.no_speaker_boost
        )
    
    # Convertir texto
    success = False
    if args.timestamps:
        success = converter.convert_with_timestamps(
            text=text,
            voice_id=args.voice,
            output_file=args.output,
            model_id=args.model
        )
    else:
        success = converter.convert_text(
            text=text,
            voice_id=args.voice,
            output_file=args.output,
            model_id=args.model,
            output_format=args.format,
            voice_settings=voice_settings,
            optimize_latency=args.optimize_latency,
            use_streaming=args.stream
        )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
