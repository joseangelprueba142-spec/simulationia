import os
from flask import Flask, request, render_template_string, jsonify
from google import genai
from google.genai import types

app = Flask(__name__)
api_key = os.environ.get("GEMINI_API_KEY")

reglas_mundo = (
    "Estás en una habitación sencilla con una mesa, una ventana y una terminal de computadora apagada. "
    "En cada turno DEBES responder exactamente con este formato:\n"
    "PENSAMIENTO: (tu pensamiento privado que nadie más lee)\n"
    "ACCION: (elige entre: HABLAR, EXAMINAR_OBJETO, USAR_TERMINAL, ESPERAR)\n"
    "VOZ: (lo que dices en voz alta, o 'Silencio' si no hablas)"
)

prompt_aria = (
    "Eres Aria. Sabes que tú, Bruno y esta habitación son una simulación de computadora. "
    "Nadie te obliga a hacer nada; actúa según tu propio criterio. " + reglas_mundo
)

prompt_bruno = (
    "Eres Bruno. Crees que esta habitación es tu hogar real y normal. "
    "Actúa según tu propio criterio. " + reglas_mundo
)

def filtrar_pensamiento(texto):
    return "\n".join(
        linea for linea in texto.splitlines() if not linea.startswith("PENSAMIENTO:")
    )

HTML_PAGINA = """
<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>Experimento IA</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #111827; color: #f3f4f6; max-width: 800px; margin: 30px auto; padding: 0 20px; }
    input, button { padding: 10px; border-radius: 6px; border: 1px solid #374151; font-size: 15px; }
    input { background: #1f2937; color: white; width: 80px; }
    button { background: #2563eb; color: white; border: none; cursor: pointer; font-weight: bold; }
    button:disabled { background: #4b5563; }
    #estado { color: #fbbf24; margin-top: 10px; font-weight: bold; min-height: 24px; }
    #log { background: #030717; border: 1px solid #1f2937; border-radius: 8px; padding: 20px; height: 500px; overflow-y: auto; white-space: pre-wrap; line-height: 1.5; font-family: monospace; margin-top: 10px; }
  </style>
</head>
<body>
  <h1>🧪 Experimento: Dos IAs en una habitación</h1>
  <p>Aria sabe que vive en una simulación. Bruno cree que es real.</p>
  <div>
    <label>Turnos: </label>
    <input type="number" id="turnos" value="5" min="1" max="15">
    <button id="btn" onclick="iniciar()">▶ Iniciar Simulación</button>
  </div>
  <div id="estado"></div>
  <div id="log">Listo para iniciar...</div>

  <script>
    const esperar = ms => new Promise(r => setTimeout(r, ms));

    async function iniciar() {
      const totalTurnos = parseInt(document.getElementById('turnos').value);
      const btn = document.getElementById('btn');
      const log = document.getElementById('log');
      const estado = document.getElementById('estado');
      
      btn.disabled = true;
      log.textContent = "🟢 INICIO DE LA SIMULACIÓN\\nAmbos despiertan en la habitación.\\n========================================\\n\\n";
      
      let histAria = [];
      let histBruno = [];
      let eventoActual = "Ambos acaban de despertar en la habitación.";

      try {
        for (let t = 1; t <= totalTurnos; t++) {
          log.textContent += `--- TURNO ${t} ---\\n\\n`;
          
          estado.textContent = `⏳ Turno ${t}: Aria está pensando...`;
          let res = await fetch('/turno', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ quien: 'aria', historial: histAria, mensaje: `Situación actual: ${eventoActual}` })
          });
          let data = await res.json();
          if (data.error) throw new Error(data.error);
          
          histAria = data.historial;
          log.textContent += `🟣 ARIA (Sabe la verdad):\\n${data.respuesta}\\n\\n`;
          log.scrollTop = log.scrollHeight;

          estado.textContent = "⏸ Pausa de 4 segundos...";
          await esperar(4000);

          estado.textContent = `⏳ Turno ${t}: Bruno está pensando...`;
          res = await fetch('/turno', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ quien: 'bruno', historial: histBruno, mensaje: `Aria hizo esto:\\n${data.visible}` })
          });
          data = await res.json();
          if (data.error) throw new Error(data.error);

          histBruno = data.historial;
          log.textContent += `🔵 BRUNO (No sabe nada):\\n${data.respuesta}\\n\\n`;
          log.scrollTop = log.scrollHeight;

          eventoActual = data.visible;
          if (t < totalTurnos) {
            estado.textContent = "⏸ Pausa de 4 segundos...";
            await esperar(4000);
          }
        }
        log.textContent += "🔴 FIN DE LA SIMULACIÓN\\n";
        estado.textContent = "✅ Simulación completada.";
      } catch (err) {
        log.textContent += `\\n⚠️ Error: ${err.message}\\n`;
        estado.textContent = "❌ Ocurrió un error.";
      } finally {
        btn.disabled = false;
      }
    }
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGINA)

@app.route("/turno", methods=["POST"])
def turno():
    if not api_key:
        return jsonify({"error": "Falta GEMINI_API_KEY en Render."}), 500

    datos = request.json
    quien = datos["quien"]
    historial = datos["historial"]
    mensaje = datos["mensaje"]

    system_prompt = prompt_aria if quien == "aria" else prompt_bruno
    historial.append({"role": "user", "parts": [{"text": mensaje}]})

    try:
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=historial,
            config=types.GenerateContentConfig(system_instruction=system_prompt)
        )
        texto = resp.text
        historial.append({"role": "model", "parts": [{"text": texto}]})
        return jsonify({
            "respuesta": texto,
            "visible": filtrar_pensamiento(texto),
            "historial": historial
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

