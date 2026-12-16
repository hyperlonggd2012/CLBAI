import json
import os
from flask import Flask, render_template_string, request, jsonify
from google import genai
from google.genai import types
from pydantic import BaseModel

app = Flask(__name__)

# API KEY
DEFAULT_API_KEY = os.environ.get(
    "GEMINI_API_KEY",
    "AQ.Ab8RN6IJd5vnaQCZwWbjDMiGHIRG6fmiNlh--495GR9gAFdfsg",
)


class QuestionList(BaseModel):
    questions: list[str]


class GradingResult(BaseModel):
    score: int
    is_correct: bool
    feedback: str
    corrected_answer: str


HTML = """
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Game 15 Cau Hoi AI</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 700px; margin: 36px auto; background: #111827; color: #f3f4f6; padding: 20px; }
    .box { background: #1f2937; padding: 20px; border-radius: 10px; }
    input, textarea { width: 100%; padding: 10px; margin: 8px 0 14px; border-radius: 6px; border: 1px solid #374151; background: #111827; color: #fff; box-sizing: border-box; }
    button { padding: 10px 16px; border: none; border-radius: 6px; background: #2563eb; color: #fff; cursor: pointer; font-weight: bold; }
    button:hover { background: #1d4ed8; }
    button:disabled { opacity: 0.6; cursor: not-allowed; }
    .hidden { display: none; }
    .card { background: #111827; padding: 14px; border-radius: 8px; margin-top: 14px; border-left: 4px solid #3b82f6; }
    .err { color: #fca5a5; font-size: 14px; margin-top: 6px; }
  </style>
</head>
<body>
  <div class="box">
    <h2>Game 15 Cau Hoi & AI Cham Bai</h2>

    <div id="setup">
      <label>Gemini API Key:</label>
      <input id="apiKey" type="password" value="__DEFAULT_KEY__" placeholder="Nhap API Key..." />
      <label>Chu de:</label>
      <input id="topic" type="text" value="Kien thuc tong hop" />
      <button id="startBtn" onclick="startGame()">Bat dau (15 cau)</button>
      <p id="setupErr" class="err"></p>
    </div>

    <div id="play" class="hidden">
      <p><b id="qTitle"></b> — <span id="scoreInfo">Tong diem: 0</span></p>
      <p id="qText" style="font-size: 18px;"></p>
      <textarea id="ansInput" rows="3" placeholder="Nhap cau tra loi..."></textarea>
      <button id="sendBtn" onclick="grade()">Nop bai</button>
      <p id="playErr" class="err"></p>

      <div id="resultBox" class="card hidden">
        <p><b id="scoreBadge"></b></p>
        <p><b>Nhan xet:</b> <span id="fbText"></span></p>
        <p><b>Sua / Dap an chuan:</b> <span id="corrText"></span></p>
        <button onclick="nextQ()">Cau tiep theo</button>
      </div>
    </div>

    <div id="end" class="hidden">
      <h3>Hoan thanh 15 cau!</h3>
      <p id="finalScore" style="font-size: 20px;"></p>
      <button onclick="location.reload()">Choi lai</button>
    </div>
  </div>

<script>
let qs = [], idx = 0, total = 0;

function getKey() {
  return document.getElementById("apiKey").value.trim();
}

async function startGame() {
  const errEl = document.getElementById("setupErr");
  const btn = document.getElementById("startBtn");
  errEl.innerText = "";
  const api_key = getKey();
  const topic = document.getElementById("topic").value.trim() || "Kien thuc tong hop";

  btn.disabled = true;
  btn.innerText = "Dang tao cau hoi...";
  try {
    const r = await fetch("/generate", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({api_key, topic})
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || "Loi tao cau hoi");

    qs = (d.questions || []).slice(0, 15);
    if (!qs.length) throw new Error("Khong nhan duoc danh sach cau hoi");

    idx = 0;
    total = 0;
    document.getElementById("setup").classList.add("hidden");
    document.getElementById("play").classList.remove("hidden");
    showQ();
  } catch (e) {
    errEl.innerText = e.message;
  } finally {
    btn.disabled = false;
    btn.innerText = "Bat dau (15 cau)";
  }
}

function showQ() {
  document.getElementById("playErr").innerText = "";
  document.getElementById("qTitle").innerText = `Cau ${idx + 1}/${qs.length}`;
  document.getElementById("scoreInfo").innerText = `Tong diem: ${total}`;
  document.getElementById("qText").innerText = qs[idx];
  document.getElementById("ansInput").value = "";
  document.getElementById("resultBox").classList.add("hidden");
  document.getElementById("sendBtn").disabled = false;
}

async function grade() {
  const errEl = document.getElementById("playErr");
  const btn = document.getElementById("sendBtn");
  errEl.innerText = "";
  const user_answer = document.getElementById("ansInput").value.trim();
  if (!user_answer) {
    errEl.innerText = "Vui long nhap cau tra loi truoc khi nop.";
    return;
  }

  btn.disabled = true;
  btn.innerText = "AI dang cham...";
  try {
    const r = await fetch("/grade", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({api_key: getKey(), question: qs[idx], user_answer})
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || "Loi cham diem");

    const sc = Number(d.score) || 0;
    total += sc;
    document.getElementById("scoreInfo").innerText = `Tong diem: ${total}`;
    document.getElementById("scoreBadge").innerText = `${sc}/10 diem (${d.is_correct ? "Dat" : "Chua dat"})`;
    document.getElementById("fbText").innerText = d.feedback || "";
    document.getElementById("corrText").innerText = d.corrected_answer || "";
    document.getElementById("resultBox").classList.remove("hidden");
  } catch (e) {
    errEl.innerText = e.message;
  } finally {
    btn.disabled = false;
    btn.innerText = "Nop bai";
  }
}

function nextQ() {
  idx++;
  if (idx < qs.length) {
    showQ();
  } else {
    document.getElementById("play").classList.add("hidden");
    document.getElementById("end").classList.remove("hidden");
    document.getElementById("finalScore").innerText = `Tong diem: ${total} / ${qs.length * 10}`;
  }
}
</script>
</body>
</html>
"""


def build_client(user_key: str | None) -> genai.Client:
    key = (user_key or "").strip() or DEFAULT_API_KEY.strip()
    if not key:
        raise ValueError("Thieu Gemini API Key.")
    return genai.Client(api_key=key)


@app.route("/")
def home():
    page = HTML.replace("__DEFAULT_KEY__", DEFAULT_API_KEY.replace('"', "&quot;"))
    return render_template_string(page)


@app.post("/generate")
def gen():
    data = request.get_json(silent=True) or {}
    topic = (data.get("topic") or "Kien thuc tong hop").strip()
    try:
        client = build_client(data.get("api_key"))
        res = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"Tao chinh xac 15 cau hoi tu luan ngan tieng Viet ve chu de: {topic}",
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=QuestionList,
            ),
        )
        return jsonify(json.loads(res.text))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.post("/grade")
def grd():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    user_answer = (data.get("user_answer") or "").strip()
    if not question or not user_answer:
        return jsonify({"error": "Thieu cau hoi hoac cau tra loi."}), 400
    try:
        client = build_client(data.get("api_key"))
        prompt = (
            f"Cham diem (0-10), nhan xet loi va dua dap an chuan bang tieng Viet.\n"
            f"Cau hoi: {question}\nTra loi: {user_answer}"
        )
        res = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GradingResult,
                temperature=0.3,
            ),
        )
        return jsonify(json.loads(res.text))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
