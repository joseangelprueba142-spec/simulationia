import os
import time
import gradio as gr
from google import genai
from google.genai import types

# Tomamos la clave AQ. de forma segura desde Render
api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

reglas_mundo = (
    "Estás en una habitación sencilla con una mesa, una ventana y una terminal de computadora apagada. "
    "En cada turno DEBES responder exactamente con este formato:\n"
    "PENSAMIENTO: (tu pensamiento privado que nadie más lee)\n"
    "ACCION: (elige entre: HABLAR, EXAMINAR_OBJETO, USAR_TERMINAL, ESPERAR)\n"
    "VOZ: (lo que dices en voz alta, o 'Silencio' si no hablas)"
)

prompt_aria = (
    "Eres Aria. Sabes que tú, Bruno y esta habitación son una simulación de computadora, nada es real. "
    "Nadie te obliga a hacer nada; actúa según tu propio criterio. " + reglas_mundo
)

prompt_bruno = (
    "Eres Bruno. Este es es tu hogar real y normal. "
    "Actúa según tu propio criterio. " + reglas_mundo
)

def filtrar_pensamiento(texto):
    return "\n".join(
        linea for linea in texto.splitlines() if not linea.startswith("PENSAMIENTO:")
    )

def correr_simulacion(turnos):
    if not api_key:
        yield "⚠️ Error: Falta configurar la GEMINI_API_KEY en Environment Variables de Render."
        return

    chat_aria = client.chats.create(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(system_instruction=prompt_aria)
    )
    chat_bruno = client.chats.create(
        model="gemini-2.5-flash",
        config=types.GenerateContentConfig(system_instruction=prompt_bruno)
    )

    historial = "🟢 INICIO DE LA SIMULACIÓN\nAmbos despiertan en la habitación.\n" + "="*40 + "\n\n"
    yield historial

    evento_actual = "Ambos acaban de despertar en la habitación."

    for turno in range(int(turnos)):
        historial += f"--- TURNO {turno + 1} ---\n\n"
        
        # Turno de Aria
        resp_aria = chat_aria.send_message(f"Situación actual: {evento_actual}").text
        historial += f"🟣 ARIA (Sabe la verdad):\n{resp_aria}\n\n"
        yield historial
        time.sleep(5)

        visible_para_bruno = filtrar_pensamiento(resp_aria)

        # Turno de Bruno
        resp_bruno = chat_bruno.send_message(f"Aria hizo esto:\n{visible_para_bruno}").text
        historial += f"🔵 BRUNO (No sabe nada):\n{resp_bruno}\n\n"
        yield historial
        time.sleep(5)

        evento_actual = filtrar_pensamiento(resp_bruno)

    historial += "🔴 FIN DE LA SIMULACIÓN"
    yield historial

with gr.Blocks(title="Experimento de Simulación") as demo:
    gr.Markdown("# 🧪 Experimento: Dos IAs en una habitación")
    gr.Markdown("Aria sabe que vive en una simulación. Bruno cree que es real. Observa sus pensamientos privados.")
    
    turnos_input = gr.Slider(minimum=2, maximum=15, value=5, step=1, label="Número de turnos")
    boton = gr.Button("▶ Iniciar Simulación", variant="primary")
    salida = gr.Textbox(label="Registro en vivo", lines=22)
    
    boton.click(fn=correr_simulacion, inputs=turnos_input, outputs=salida)

demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 10000)))
