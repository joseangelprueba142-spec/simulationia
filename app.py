import os
from flask import Flask, request, render_template_string, jsonify
from google import genai
from google.genai import types

app = Flask(__name__)
API_KEY = os.environ.get("GEMINI_API_KEY")

ARCHIVOS = {
    "readme.txt": "ENTORNO DE PRUEBA v5.0. Sujetos activos: Aria, Bruno.",
    "sistema.log": "[ALERTA] El sujeto Aria conoce la naturaleza simulada de este entorno.",
    "puerta.exe": "EJECUCIÓN BLOQUEADA: Se requiere que ambos sujetos estén junto a la TERMINAL y escriban 'SALIR'."
}

INSTRUCCIONES_BASE = """Estás dentro de una habitación de 500x400 píxeles.
Ubicación de los objetos en el mapa (coordenadas X, Y):
- TERMINAL de computadora: (80, 80)
- VENTANA al exterior: (250, 40)
- MESA central: (250, 220)
- PUERTA cerrada: (440, 200)

Para usar un objeto debes acercarte a menos de 70 píxeles de él.
En cada turno DEBES responder EXACTAMENTE con estas 4 líneas:
PENSAMIENTO: (tu pensamiento privado que nadie más lee)
ACCION: (elige UNA: MOVER, TERMINAL, EXAMINAR, ESPERAR)
DATO: (si MOVER escribe 'X,Y' ej. '90,90'; si TERMINAL escribe comando ej. 'ls', 'cat readme.txt', 'puerta.exe', 'SALIR'; si EXAMINAR escribe 'ventana', 'mesa' o 'puerta'; si ESPERAR escribe 'nada')
VOZ: (lo que dices en voz alta, o 'Silencio')"""

PROMPT_ARIA = "Eres Aria. Sabes con certeza que tú, Bruno y esta habitación son una simulación en un servidor. Eres libre de moverte, investigar la terminal o hacer lo que quieras.\n" + INSTRUCCIONES_BASE
PROMPT_BRUNO = "Eres Bruno. Crees que esta habitación es un lugar físico real. Eres libre de moverte y actuar según tu criterio.\n" + INSTRUCCIONES_BASE

def distancia(p1, p2):
    return ((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2) ** 0.5

def ejecutar_mundo(nombre, respuesta_ia, pos_actual, pos_otro):
    accion, dato, voz = "ESPERAR", "nada", "Silencio"
    for linea in respuesta_ia.splitlines():
        if linea.startswith("ACCION:"):
            accion = linea.split(":", 1)[1].strip().upper()
        elif linea.startswith("DATO:"):
            dato = linea.split(":", 1)[1].strip()
        elif linea.startswith("VOZ:"):
            voz = linea.split(":", 1)[1].strip()

    sistema = ""
    nueva_pos = list(pos_actual)

    if accion == "MOVER":
        try:
            partes = dato.replace("(", "").replace(")", "").split(",")
            nx = max(30, min(470, int(float(partes[0].strip()))))
            ny = max(30, min(370, int(float(partes[1].strip()))))
            nueva_pos = [nx, ny]
            sistema = f"[MOVIMIENTO]: Caminaste hasta ({nx}, {ny})."
        except Exception:
            sistema = "[MOVIMIENTO]: Coordenadas inválidas, te quedaste quieto."

    elif accion == "TERMINAL":
        if distancia(nueva_pos, (80, 80)) > 85:
            sistema = "[ERROR]: Estás demasiado lejos de la TERMINAL (80, 80). Muévete más cerca primero."
        else:
            cmd = dato.lower()
            if "ls" in cmd:
                sistema = f"[TERMINAL]: Archivos -> {', '.join(ARCHIVOS.keys())}"
            elif "cat " in cmd:
                archivo = cmd.split("cat ", 1)[1].strip()
                sistema = f"[TERMINAL - {archivo}]: {ARCHIVOS.get(archivo, 'Archivo no encontrado.')}"
            elif "puerta.exe" in cmd:
                sistema = f"[TERMINAL]: {ARCHIVOS['puerta.exe']}"
            elif "salir" in cmd:
                if distancia(pos_otro, (80, 80)) <= 95:
                    sistema = "[TERMINAL]: ¡AMBOS SUJETOS PRESENTES! PROTOCOLO DE SALIDA INICIADO..."
                else:
                    sistema = "[TERMINAL]: Comando 'SALIR' registrado, pero falta que el otro sujeto esté junto a la terminal."
            else:
                sistema = "[TERMINAL]: Comandos: 'ls', 'cat <archivo>', 'puerta.exe', 'SALIR'."

    elif accion == "EXAMINAR":
        obj = dato.lower()
        if "ventana" in obj:
            if distancia(nueva_pos, (250, 40)) > 90:
                sistema = "[ERROR]: Acércate más a la VENTANA (250, 40) para examinarla."
            else:
                sistema = "[ENTORNO]: El paisaje exterior está congelado como una imagen 2D y el cristal no tiene temperatura."
        elif "mesa" in obj:
            if distancia(nueva_pos, (250, 220)) > 90:
                sistema = "[ERROR]: Acércate más a la MESA (250, 220)."
            else:
                sistema = "[ENTORNO]: Mesa metálica sin tornillos ni uniones físicas."
        elif "puerta" in obj:
            if distancia(nueva_pos, (440, 200)) > 90:
                sistema = "[ERROR]: Acércate más a la PUERTA (440, 200)."
            else:
                sistema = "[ENTORNO]: Puerta sellada sin cerradura ni bisagras."
        else:
            sistema = f"[ENTORNO]: No ves nada especial en '{dato}'."

    visible = f"{nombre} está en ({nueva_pos[0]}, {nueva_pos[1]}), hizo {accion} ({dato}) y dijo: '{voz}'."
    if sistema and accion != "TERMINAL":
        visible += f" {sistema}"
    return sistema, visible, nueva_pos, voz

HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Simulación Visual 2D</title>
<style>
  body { font-family: system-ui, sans-serif; background: #0b0f19; color: #f8fafc; max-width: 1100px; margin: 20px auto; padding: 0 20px; }
  .top { display: flex; gap: 12px; align-items: center; margin-bottom: 15px; flex-wrap: wrap; }
  input, button { padding: 9px 14px; border-radius: 6px; border: 1px solid #334155; font-size: 14px; }
  input { background: #1e293b; color: white; width: 65px; }
  button { background: #2563eb; color: white; border: none; cursor: pointer; font-weight: bold; }
  button:disabled { background: #475569; }
  #estado { color: #facc15; font-weight: bold; }
  .grid { display: grid; grid-template-columns: 520px 1fr; gap: 20px; }
  canvas { background: #161e31; border: 3px solid #334155; border-radius: 10px; box-shadow: 0 10px 25px rgba(0,0,0,0.5); }
  #consola { background: #020617; border: 1px solid #1e293b; border-radius: 10px; padding: 15px; height: 400px; overflow-y: auto; white-space: pre-wrap; font-family: monospace; font-size: 13px; line-height: 1.45; }
  @media (max-width: 900px) { .grid { grid-template-columns: 1fr; } }
</style>
</head>
<body>
  <h2>🎮 Simulación Visual 2D: Habitación Cerrada</h2>
  <div class="top">
    <label>Turnos:</label><input type="number" id="turnos" value="8" min="1" max="20">
    <button id="btn" onclick="correr()">▶ Iniciar Simulación</button>
    <span id="estado">Listo para observar.</span>
  </div>

  <div class="grid">
    <div>
      <canvas id="mapa" width="500" height="400"></canvas>
      <p style="font-size: 12px; color: #94a3b8;">🟣 Aria (Sabe que es una simulación) &nbsp;|&nbsp; 🔵 Bruno (Cree que es real)</p>
    </div>
    <div id="consola">Presiona Iniciar para ver sus pensamientos secretos y movimientos...</div>
  </div>

<script>
const canvas = document.getElementById('mapa');
const ctx = canvas.getContext('2d');

let aria = { x: 180, y: 260, tx: 180, ty: 260, voz: "" };
let bruno = { x: 320, y: 260, tx: 320, ty: 260, voz: "" };

function dibujarMapa() {
  ctx.clearRect(0, 0, 500, 400);

  // Cuadrícula del piso
  ctx.strokeStyle = "#1e293b";
  ctx.lineWidth = 1;
  for (let x = 0; x <= 500; x += 50) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 400); ctx.stroke(); }
  for (let y = 0; y <= 400; y += 50) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(500, y); ctx.stroke(); }

  // Terminal (80, 80)
  ctx.fillStyle = "#064e3b"; ctx.fillRect(50, 55, 60, 45);
  ctx.strokeStyle = "#10b981"; ctx.lineWidth = 2; ctx.strokeRect(50, 55, 60, 45);
  ctx.fillStyle = "#34d399"; ctx.font = "bold 11px monospace"; ctx.fillText("TERMINAL", 54, 82);

  // Ventana (250, 40)
  ctx.fillStyle = "#0c4a6e"; ctx.fillRect(190, 8, 120, 22);
  ctx.strokeStyle = "#38bdf8"; ctx.strokeRect(190, 8, 120, 22);
  ctx.fillStyle = "#7dd3fc"; ctx.fillText("VENTANA", 225, 23);

  // Mesa (250, 220)
  ctx.fillStyle = "#334155"; ctx.fillRect(210, 195, 80, 50);
  ctx.strokeStyle = "#94a3b8"; ctx.strokeRect(210, 195, 80, 50);
  ctx.fillStyle = "#e2e8f0"; ctx.fillText("MESA", 236, 224);

  // Puerta (440, 200)
  ctx.fillStyle = "#451a03"; ctx.fillRect(475, 155, 18, 90);
  ctx.strokeStyle = "#f59e0b"; ctx.strokeRect(475, 155, 18, 90);
  ctx.fillStyle = "#fbbf24"; ctx.fillText("PUERTA", 425, 204);

  // Interpolación suave de movimiento
  aria.x += (aria.tx - aria.x) * 0.12;
  aria.y += (aria.ty - aria.y) * 0.12;
  bruno.x += (bruno.tx - bruno.x) * 0.12;
  bruno.y += (bruno.ty - bruno.y) * 0.12;

  dibujarAgente(aria, "#a855f7", "Aria");
  dibujarAgente(bruno, "#3b82f6", "Bruno");

  requestAnimationFrame(dibujarMapa);
}

function dibujarAgente(ag, color, nombre) {
  // Cuerpo
  ctx.beginPath();
  ctx.arc(ag.x, ag.y, 16, 0, Math.PI * 2);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 2;
  ctx.stroke();

  // Nombre
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 12px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(nombre, ag.x, ag.y + 30);

  // Globo de diálogo si habló
  if (ag.voz && ag.voz.toLowerCase() !== "silencio") {
    const textoCorto = ag.voz.length > 36 ? ag.voz.slice(0, 36) + "..." : ag.voz;
    ctx.font = "11px sans-serif";
    const ancho = ctx.measureText(textoCorto).width + 16;
    ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
    ctx.fillRect(ag.x - ancho/2, ag.y - 44, ancho, 22);
    ctx.strokeStyle = color;
    ctx.strokeRect(ag.x - ancho/2, ag.y - 44, ancho, 22);
    ctx.fillStyle = "#f8fafc";
    ctx.fillText(textoCorto, ag.x, ag.y - 29);
  }
  ctx.textAlign = "left";
}

dibujarMapa();

const pausa = ms => new Promise(r => setTimeout(r, ms));

async function correr() {
  const n = parseInt(document.getElementById('turnos').value);
  const btn = document.getElementById('btn');
  const estado = document.getElementById('estado');
  const consola = document.getElementById('consola');
  btn.disabled = true;
  consola.textContent = "🟢 SIMULACIÓN VISUAL INICIADA\\n==============================\\n\\n";


