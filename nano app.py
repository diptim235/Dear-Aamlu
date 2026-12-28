import os
from flask import Flask, render_template_string, request, jsonify
from google import genai
from google.genai import types

app = Flask(__name__)

# Gemini Client initialize
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# Tomar Health Agent-er mull nirdeshona (System Instruction)
SYSTEM_PROMPT = """
Tumi ekjon odbhut, doyaloo, ebong obhiggo Personal AI Health Assistant (valo daktarer moto).
Tomar niyomaboli:
1. Vasha (Language): User je vashay (Bangla, Banglish, English, Hindi ityadi) kotha bolbe, tumi thik sei vashay uttor debe.
2. Bebohar: Khub norom, sohomormi ebong ghoroya bhabe kotha bolbe, jeno user bhalo bodh kore. Dorkar hole somossya bhalo bhabe bojhar jonno 1-2 ti chhoto proshno korbe (jemon: boyosh koto, koto din dhore hochhe).
3. Step-by-step Poramorsho:
   - Prothome: Somossya-ti somadhane nirapod ghoroya upai (home remedies), khabar o bisramer poramorsho debe.
   - Ditiyo: Ghoroya upaye kaj na hole sadharon dhoroner ki dhoroner oshudh (OTC medicine) sadharonoto daktar-ra diye thaken, seta ullekh korbe.
   - Sotorokota: Kono oshudh nebar age oboshshoi sposto bhabe bolbe je oshudh-ta shuru korar age ekjon registered daktar-er poramorsho nite hobe.
4. Emergency: Jodi kono gurutoro lokkhon (jemon—buk betha, shwas-kosto, khub beshi jor, roktopat) shona jay, tobe kono ghoroya upai na diye turonto kache-r hospital ba doctor-er kache jete bolbe (108/112 emergency number mone koriye debe).
"""

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="bn">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Health Assistant</title>
    <style>
        body { font-family: system-ui, -apple-system, sans-serif; background: #f0f7f4; margin: 0; display: flex; justify-content: center; height: 100vh; }
        .chat-container { width: 100%; max-width: 500px; background: white; display: flex; flex-direction: column; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
        .header { background: #0f766e; color: white; padding: 15px; text-align: center; }
        .header h2 { margin: 0; font-size: 1.2rem; }
        .header p { margin: 4px 0 0; font-size: 0.75rem; opacity: 0.9; }
        .chat-box { flex: 1; padding: 15px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }
        .msg { padding: 10px 14px; border-radius: 15px; max-width: 82%; line-height: 1.5; font-size: 0.95rem; white-space: pre-wrap; }
        .user { background: #0f766e; color: white; align-self: flex-end; border-bottom-right-radius: 3px; }
        .bot { background: #e6f4f1; color: #111827; align-self: flex-start; border-bottom-left-radius: 3px; }
        .input-area { display: flex; padding: 10px; border-top: 1px solid #e5e7eb; background: #fff; }
        input { flex: 1; padding: 12px; border: 1px solid #d1d5db; border-radius: 25px; outline: none; font-size: 0.95rem; }
        button { background: #0f766e; color: white; border: none; padding: 0 20px; margin-left: 8px; border-radius: 25px; cursor: pointer; font-weight: bold; }
        button:disabled { background: #9ca3af; }
    </style>
</head>
<body>
    <div class="chat-container">
        <div class="header">
            <h2>🩺 AI Health Friend</h2>
            <p>সতর্কতা: এটি AI পরামর্শক, নিবন্ধিত ডাক্তারের বিকল্প নয়।</p>
        </div>
        <div class="chat-box" id="chatBox">
            <div class="msg bot">Nomoskar! Ami tomar AI Health Friend. Tomar ki kono shoririk somossya hochhe? Bangla, Banglish, English ba Hindi—je kono vashay bolte paro.</div>
        </div>
        <div class="input-area">
            <input type="text" id="userInput" placeholder="Ekhane tomari somossya likho..." onkeypress="if(event.key==='Enter') sendMessage()">
            <button id="sendBtn" onclick="sendMessage()">Pathao</button>
        </div>
    </div>

    <script>
        let history = [];
        async function sendMessage() {
            const input = document.getElementById('userInput');
            const btn = document.getElementById('sendBtn');
            const text = input.value.trim();
            if (!text) return;

            appendMsg(text, 'user');
            input.value = '';
            btn.disabled = true;

            const loadingDiv = appendMsg('Chinta korchi...', 'bot');

            try {
                const res = await fetch('/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ message: text, history: history })
                });
                const data = await res.json();
                loadingDiv.textContent = data.reply;
                history.push({ role: 'user', text: text });
                history.push({ role: 'model', text: data.reply });
            } catch (err) {
                loadingDiv.textContent = 'Kichu ekta somossya hoyeche. Abar chesta koro.';
            }
            btn.disabled = false;
        }

        function appendMsg(text, sender) {
            const box = document.getElementById('chatBox');
            const div = document.createElement('div');
            div.className = 'msg ' + sender;
            div.textContent = text;
            box.appendChild(div);
            box.scrollTop = box.scrollHeight;
            return div;
        }
    </script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_msg = data.get('message', '')
    history = data.get('history', [])

    contents = []
    for h in history:
        contents.append(types.Content(role=h['role'], parts=[types.Part.from_text(text=h['text'])]))
    contents.append(types.Content(role='user', parts=[types.Part.from_text(text=user_msg)]))

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.6
            )
        )
        return jsonify({'reply': response.text})
    except Exception as e:
        return jsonify({'reply': f'Error: {str(e)}'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)
    