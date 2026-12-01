
import os
import json
import base64
import requests

from flask import Flask, request, jsonify, send_from_directory
from openai import OpenAI

app = Flask(__name__)


# =====================================
# INICIO DE VITANOVA
# =====================================

@app.route("/")
def inicio():
    return "¡El servidor de VITANOVA está funcionando!"


# =====================================
# ESCANEAR COMIDA CON IA
# =====================================

@app.route("/analizar", methods=["POST"])
def analizar():

    imagen = request.get_data()

    if not imagen:
        return jsonify({
            "error": "No se recibió ninguna imagen"
        }), 400

    tipo = request.headers.get("Content-Type", "")

    if "image/png" in tipo:
        formato = "image/png"
    elif "image/webp" in tipo:
        formato = "image/webp"
    else:
        formato = "image/jpeg"

    foto = base64.b64encode(imagen).decode("utf-8")
    imagen_url = f"data:{formato};base64,{foto}"

    try:
        cliente = OpenAI()

        respuesta = cliente.responses.create(
            model="gpt-5.5",
            input=[{
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            "Observa esta comida. Devuelve únicamente "
                            "un objeto JSON con las claves alimento, "
                            "calorias, carbohidratos, proteinas y grasas. "
                            "Estima los nutrientes de la porción visible. "
                            "Usa números para los nutrientes y aclara "
                            "que son aproximados."
                        )
                    },
                    {
                        "type": "input_image",
                        "image_url": imagen_url
                    }
                ]
            }]
        )

        datos = json.loads(respuesta.output_text)
        return jsonify(datos)

    except Exception:
        app.logger.exception("Error al analizar comida")

        return jsonify({
            "error": "No se pudo analizar la imagen"
        }), 500


# =====================================
# BUSCADOR DE YOUTUBE
# =====================================

@app.route("/musica/buscar", methods=["GET"])
def buscar_musica():

    consulta = request.args.get("q", "").strip()

    if not consulta:
        return jsonify({
            "error": "Escribe una canción"
        }), 400

    api_key = os.environ.get("YOUTUBE_API_KEY")

    if not api_key:
        return jsonify({
            "error": "Falta configurar YOUTUBE_API_KEY en Render"
        }), 500

    try:

        respuesta = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet",
                "q": consulta,
                "type": "video",
                "maxResults": 10,
                "key": api_key
            },
            timeout=20
        )

        try:
            datos = respuesta.json()
        except ValueError:
            return jsonify({
                "error": "Google devolvió una respuesta no válida"
            }), 502

        # Mostrar el motivo real si Google rechaza la búsqueda

        if respuesta.status_code != 200:

            error_google = datos.get("error", {})
            errores = error_google.get("errors", [])

            razon = "no_especificado"

            if errores:
                razon = errores[0].get(
                    "reason",
                    "no_especificado"
                )

            # Algunas respuestas de Google incluyen más detalles
            for detalle_error in error_google.get("details", []):
                if isinstance(detalle_error, dict):
                    if detalle_error.get("reason"):
                        razon = detalle_error["reason"]

            mensaje = error_google.get(
                "message",
                "Google no explicó el error"
            )

            app.logger.error(
                "YouTube HTTP %s | razon=%s | %s",
                respuesta.status_code,
                razon,
                mensaje
            )

            return jsonify({
                "error": "Google rechazó la búsqueda",
                "codigo_http": respuesta.status_code,
                "razon_google": razon,
                "detalle": mensaje
            }), 502

        # Crear la lista de canciones

        canciones = []

        for item in datos.get("items", []):

            video_id = item.get("id", {}).get("videoId")

            if not video_id:
                continue

            snippet = item.get("snippet", {})

            canciones.append({
                "titulo": snippet.get("title", "Sin título"),
                "canal": snippet.get("channelTitle", "Desconocido"),
                "video_id": video_id,
                "url": (
                    "https://www.youtube.com/watch?v="
                    + video_id
                ),
                "reproductor": (
                    "https://www.youtube.com/embed/"
                    + video_id
                )
            })

        return jsonify({
            "canciones": canciones
        })

    except requests.RequestException:
        app.logger.exception("Error de conexión con YouTube")

        return jsonify({
            "error": "No se pudo conectar con YouTube"
        }), 502


# =====================================
# PAGINA DE MUSICA
# =====================================

@app.route("/musica")
def pagina_musica():

    return send_from_directory(
        os.path.dirname(os.path.abspath(__file__)),
        "musica.html"
    )
