\
import os
import json
import base64
import requests

from flask import Flask, request, jsonify, send_from_directory
from openai import OpenAI

app = Flask(__name__)


# =====================================
# INICIO DEL SERVIDOR
# =====================================

@app.route("/")
def inicio():
    return "¡El servidor de VITANOVA está funcionando!"


# =====================================
# ESCANEAR COMIDA CON INTELIGENCIA ARTIFICIAL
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
                            "un objeto JSON válido con las claves "
                            "alimento, calorias, carbohidratos, "
                            "proteinas y grasas. Estima los nutrientes "
                            "de la porción visible. Usa números para "
                            "los nutrientes y aclara que son aproximados."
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
        app.logger.exception("Error al analizar la imagen")

        return jsonify({
            "error": "No se pudo analizar la imagen"
        }), 500


# =====================================
# BUSCADOR DE CANCIONES DE YOUTUBE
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

        if respuesta.status_code != 200:

            try:
                error_google = respuesta.json()

                detalle = error_google.get(
                    "error", {}
                ).get(
                    "message",
                    "Google no explicó el error"
                )

            except (ValueError, AttributeError):
                detalle = "Respuesta no válida de Google"

            app.logger.error(
                "YouTube API error %s: %s",
                respuesta.status_code,
                detalle
            )

            return jsonify({
                "error": "Error al buscar canciones",
                "detalle": detalle
            }), 502

        datos = respuesta.json()

        canciones = []

        for item in datos.get("items", []):

            video_id = item["id"]["videoId"]
            snippet = item["snippet"]

            canciones.append({
                "titulo": snippet["title"],
                "canal": snippet["channelTitle"],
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
        app.logger.exception(
            "Error de conexión con YouTube"
        )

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
