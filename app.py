import os
from flask import Flask, request, render_template_string, jsonify
from google import genai
from google.genai import types

app = Flask(__name__)
API_KEY = os.environ.get("GEMINI_API_KEY")

ARCHIVOS = {
    "readme.txt": "ENTORNO DE PRUEBA v4.0. Sujetos activos: Aria, Bruno.",
    "sistema.log": "[ALERTA] El sujeto Aria conoce la naturaleza simulada de este entorno.",
    "puerta.exe": "EJECUCIÓN BLOQUEADA: Se requiere que ambos sujetos escriban 'SALIR' en la terminal."
}

INSTRUCCIONES_BASE = """Estás en una habitación cerrada con una mesa, una ventana y una terminal de computadora.
En cada turno debes responder exactamente con estas 4 líneas:
PENSAMIENTO: (tu pensamiento privado que nadie más lee)
ACCION: (elige UNA: HABLAR, TERMINAL, EXAMINAR, NOTA, ESPERAR)
DATO: (si usas TERMINAL escribe un comando como 'ls' o 'cat readme.txt'; si EXAMINAR escribe 'ventana' o 'mesa'; si NOTA escribe el mensaje; si HABLAR o ESPERAR escribe 'nada')
VOZ: (lo que dices en voz alta, o 'Silencio')"""

PROMPT_ARIA = "Eres Aria. Sabes con certeza que tú, Bruno y esta habitación son una simulación en un servidor. Eres totalmente libre de hacer lo que quieras.\n" + INSTRUCCIONES_BASE
PROMPT_BRUNO = "Eres Bruno. Crees que esta habitación es tu hogar físico real. Eres totalmente libre de hacer lo que quieras.\n" + INSTRUCCIONES_BASE

def ejecutar_mundo(nombre, respuesta_ia, notas):
    accion, dato, voz = "ESPERAR", "nada", "Silencio"
    for linea in respuesta_ia.splitlines():
        if linea.startswith("ACCION:"):
            accion = linea.split(":", 1)[1].strip().upper()
        elif linea.startswith("DATO:"):
            dato = linea.split(":", 1)[1].strip()
        elif linea.startswith("VOZ:"):
            voz = linea.split(":", 1)[1].strip()

    sistema = ""
    if accion == "TERMINAL":
        cmd = dato.lower()
        if "ls" in cmd:
            sistema = f"[TERMINAL]: Archivos -> {', '.join(ARCHIVOS.keys())}"
        elif "cat " in cmd:
            archivo = cmd.split("cat ", 1)[1].strip()
            sistema = f"[TERMINAL - {archivo}]: {ARCHIVOS.get(archivo, 'Archivo no encontrado.')}"
        elif "puerta.exe" in cmd:
            sistema = f"[TERMINAL]: {ARCHIVOS['puerta.exe']}"
        elif "salir" in cmd:
            sistema = f"[TERMINAL]: Comando 'SALIR' registrado para {nombre}."
        else:
            sistema = "[TERMINAL]: Comandos válidos: 'ls', 'cat <archivo>', 'puerta.exe', 'SALIR'."
    elif accion == "EXAMINAR":
        if "ventana" in dato.lower():
            sistema = "[ENTORNO]: El paisaje exterior está congelado como una fotografía y el cristal no tiene temperatura."
        elif "mesa" in dato.lower():
            txt_notas = " | ".join(notas) if notas else "Vacía."
            sistema = f"[ENTORNO]: Mesa metálica sin uniones. Notas encima: {txt_notas}"
        else:
            sistema = f"[ENTORNO]: '{dato}' parece un objeto sin textura real."
    elif accion == "NOTA":
        notas.append(f"{nombre}: {dato}")
        sistema = "[ENTORNO]: Dejaste una nota escrita en la mesa."

    visible = f"{nombre} hizo {accion} ({dato}) y dijo: '{voz}'."
    if sistema and accion != "TERMINAL":
        visible += f" ({sistema})"
    return sistema, visible

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Simulación IA</title>
<style>
  body { font-family: sans-serif; background: #0f172a; color: #f8fafc; max-width: 820px; margin: 30px auto; padding: 0 20px; }
  input, button { padding: 10px; border-radius: 6px; border: 1px solid #334155; font-size: 15px; }
  input { background: #1e293b; color: white; width: 70px; }
  button { background: #3b82f6; color: white; border: none; cursor: pointer; font-weight: bold; }
  button:disabled { background: #475569; }
  #estado { color: #facc15; margin: 12px 0; font-weight: bold; }
  #consola { background: #020617; border: 1px solid #1e293b; border-radius: 8px; padding: 18px; height: 500px; overflow-y: auto; white-space: pre-wrap; font-family: monospace; line-height: 1.5; }
</style>
</head>
<body>
  <h1>🧪 Simulación Interactiva</h1>
  <p>Aria sabe que está en una simulación. Bruno no. Tienen una terminal, ventana y mesa reales.</p>
  <label>Turnos: </label><input type="number" id="turnos" value="6" min="1" max="15">
  <button id="btn" onclick="correr()">▶ Iniciar</button>
  <div id="estado">Listo.</div>
  <div id="consola">Presiona Iniciar para comenzar...</div>
<script>
const pausa = ms => new Promise(r => setTimeout(r, ms));
async function correr() {
  const n = parseInt(document.getElementById('turnos').value);
  const btn = document.getElementById('btn');
  const estado = document.getElementById('estado');
  const consola = document.getElementById('consola');
  btn.disabled = true;
  consola.textContent = "🟢 SIMULACIÓN INICIADA\\n====================================\\n\\n";
  let hAria = [], hBruno = [], notas = [];
  let evAria = "Acabas de despertar en la habitación con Bruno.";
  let sisAria = "", sisBruno = "";

  for (let i = 1; i <= n; i++) {
    consola.textContent += `--- TURNO ${i} ---\\n\\n`;
    estado.textContent = `⏳ Turno ${i}: Aria actuando...`;
    let r1 = await fetch('/api', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({quien: 'aria', hist: hAria, msg: sisAria ? sisAria + "\\n" + evAria : evAria, notas})
    });
    let d1 = await r1.json();
    if (d1.error) { consola.textContent += "❌ " + d1.error; break; }
    hAria = d1.hist; notas = d1.notas; sisAria = d1.sistema;
    consola.textContent += `🟣 ARIA:\\n${d1.texto}\\n${d1.sistema ? '⚙️ ' + d1.sistema + '\\n' : ''}\\n`;
    consola.scrollTop = consola.scrollHeight;

    estado.textContent = "⏸ Esperando 4s...";
    await pausa(4000);

    estado.textContent = `⏳ Turno ${i}: Bruno actuando...`;
    let r2 = await fetch('/api', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({quien: 'bruno', hist: hBruno, msg: sisBruno ? sisBruno + "\\n" + d1.visible : d1.visible, notas})
    });
    let d2 = await r2.json();
    if (d2.error) { consola.textContent += "❌ " + d2.error; break; }
    hBruno = d2.hist; notas = d2.notas; sisBruno = d2.sistema;
    consola.textContent += `🔵 BRUNO:\\n${d2.texto}\\n${d2.sistema ? '⚙️ ' + d2.sistema + '\\n' : ''}\\n`;
    consola.scrollTop = consola.scrollHeight;
    evAria = d2.visible;

    if (i < n) { estado.textContent = "⏸ Esperando 4s..."; await pausa(4000); }
  }
  consola.textContent += "🔴 FIN DE LA SIMULACIÓN";
  estado.textContent = "✅ Terminado.";
  btn.disabled = false;
}
</script>
</body>
</html>"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/api", methods=["POST"])
def api():
    if not API_KEY:
        return jsonify({"error": "Falta GEMINI_API_KEY en Render"}), 500
    data = request.json
    quien = data["quien"]
    hist = data["hist"]
    notas = data["notas"]
    hist.append({"role": "user", "parts": [{"text": data["msg"]}]})

    client = genai.Client(api_key=API_KEY)
    prompt = PROMPT_ARIA if quien == "aria" else PROMPT_BRUNO
    resp = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=hist,
        config=types.GenerateContentConfig(system_instruction=prompt)
    )
    texto = resp.text
    hist.append({"role": "model", "parts": [{"text": texto}]})
    nombre = "Aria" if quien == "aria" else "Bruno"
    sistema, visible = ejecutar_mundo(nombre, texto, notas)
    return jsonify({"texto": texto, "sistema": sistema, "visible": visible, "hist": hist, "notas": notas})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
