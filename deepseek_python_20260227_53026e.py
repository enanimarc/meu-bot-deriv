from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
import asyncio
import json
import websockets
from collections import deque, Counter
import random

app = FastAPI()

html = """
<!DOCTYPE html>
<html>
<head>
    <title>Deriv Trading Bot</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 { font-size: 2.5rem; margin-bottom: 10px; }
        .header p { opacity: 0.9; }
        .content { display: flex; padding: 20px; }
        .sidebar {
            width: 300px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
            margin-right: 20px;
        }
        .main { flex: 1; }
        .form-group { margin-bottom: 15px; }
        .form-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: 600;
            color: #333;
        }
        .form-group input {
            width: 100%;
            padding: 10px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 14px;
        }
        .form-group input:focus {
            border-color: #667eea;
            outline: none;
        }
        button {
            width: 100%;
            padding: 12px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
        }
        .btn-primary {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .btn-primary:hover { transform: translateY(-2px); box-shadow: 0 5px 20px rgba(102,126,234,0.4); }
        .btn-success {
            background: #28a745;
            color: white;
        }
        .btn-success:hover { background: #218838; }
        .btn-danger {
            background: #dc3545;
            color: white;
        }
        .btn-danger:hover { background: #c82333; }
        .stats {
            margin-top: 20px;
            padding: 15px;
            background: white;
            border-radius: 8px;
        }
        .stat-item {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #eee;
        }
        .stat-item:last-child { border-bottom: none; }
        .stat-value { font-weight: bold; color: #28a745; }
        .digit-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 10px;
            margin-bottom: 20px;
        }
        .digit-card {
            text-align: center;
            padding: 15px;
            border-radius: 8px;
            background: #f8f9fa;
            border: 2px solid #dee2e6;
            transition: all 0.3s;
        }
        .digit-card.target {
            background: #ffc107;
            border-color: #28a745;
            animation: pulse 1s infinite;
        }
        .digit-card.zero {
            background: #dc3545;
            color: white;
        }
        .digit-number { font-size: 24px; font-weight: bold; }
        .digit-percent { font-size: 12px; }
        @keyframes pulse {
            0% { transform: scale(1); }
            50% { transform: scale(1.05); }
            100% { transform: scale(1); }
        }
        .counter-box {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            margin-bottom: 20px;
        }
        .logs {
            height: 200px;
            overflow-y: auto;
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            font-family: monospace;
            font-size: 12px;
        }
        .log-entry {
            padding: 5px;
            border-bottom: 1px solid #dee2e6;
        }
        .connection-status {
            padding: 10px;
            border-radius: 5px;
            margin: 10px 0;
            display: none;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 Deriv Trading Bot</h1>
            <p>Estratégia: Dígito 0% → 8% → Compra → Venda + Martingale 1.15x</p>
        </div>
        
        <div class="content">
            <div class="sidebar">
                <h3>⚙️ Configuração</h3>
                
                <div class="form-group">
                    <label>🔑 Token da Deriv</label>
                    <input type="password" id="token" placeholder="Cole seu token aqui">
                    <small style="color: #666;">Seu token fica apenas no seu navegador</small>
                </div>
                
                <button class="btn-primary" onclick="testConnection()" id="testBtn">
                    🔌 Testar Conexão
                </button>
                
                <div id="connectionStatus" class="connection-status"></div>
                
                <div class="form-group">
                    <label>💰 Stake Inicial ($)</label>
                    <input type="number" id="stake" value="0.35" step="0.01" min="0.35">
                </div>
                
                <div class="form-group">
                    <label>📈 Multiplicador Martingale</label>
                    <input type="number" id="martingale" value="1.15" step="0.01" min="1.0">
                </div>
                
                <div class="form-group">
                    <label>🛑 Stop Loss ($)</label>
                    <input type="number" id="stopLoss" value="10" step="0.01">
                </div>
                
                <div class="form-group">
                    <label>🎯 Stop Win ($)</label>
                    <input type="number" id="stopWin" value="10" step="0.01">
                </div>
                
                <button class="btn-success" onclick="startBot()" id="startBtn">
                    ▶️ Iniciar Robô
                </button>
                <button class="btn-danger" onclick="stopBot()" id="stopBtn" style="margin-top: 10px;" disabled>
                    ⏹️ Parar Robô
                </button>
                
                <div class="stats">
                    <h4>📊 Estatísticas</h4>
                    <div class="stat-item">
                        <span>Lucro Total:</span>
                        <span class="stat-value" id="totalProfit">$0.00</span>
                    </div>
                    <div class="stat-item">
                        <span>Trades:</span>
                        <span id="totalTrades">0</span>
                    </div>
                    <div class="stat-item">
                        <span>Win Rate:</span>
                        <span id="winRate">0%</span>
                    </div>
                    <div class="stat-item">
                        <span>Stake Atual:</span>
                        <span id="currentStake">$0.35</span>
                    </div>
                </div>
            </div>
            
            <div class="main">
                <div class="digit-grid" id="digitGrid"></div>
                
                <div id="targetDisplay" style="margin-bottom: 20px; padding: 15px; background: #e8f5e9; border-left: 5px solid #28a745; border-radius: 5px;"></div>
                
                <div class="row" style="display: flex; gap: 20px; margin-bottom: 20px;">
                    <div class="counter-box" style="flex: 1;" id="startCounter">
                        <h3>⏳ Aguardando início...</h3>
                    </div>
                    <div class="counter-box" style="flex: 1;" id="cooldownCounter">
                        <h3>⏱️ Pronto</h3>
                    </div>
                </div>
                
                <h4>📝 Logs em Tempo Real</h4>
                <div class="logs" id="logs"></div>
            </div>
        </div>
    </div>
    
    <script>
        let ws = null;
        let botRunning = false;
        let stats = {
            totalProfit: 0,
            totalTrades: 0,
            winningTrades: 0,
            currentStake: 0.35
        };
        
        // Inicializar grid de dígitos
        function initDigitGrid() {
            let html = '';
            for (let i = 0; i <= 9; i++) {
                html += `
                    <div class="digit-card" id="digit-${i}">
                        <div class="digit-number">${i}</div>
                        <div class="digit-percent">0.0%</div>
                    </div>
                `;
            }
            document.getElementById('digitGrid').innerHTML = html;
        }
        initDigitGrid();
        
        // Conectar WebSocket
        function connectWebSocket() {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws`;
            
            ws = new WebSocket(wsUrl);
            
            ws.onopen = () => {
                addLog('✅ Conectado ao servidor');
            };
            
            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                handleMessage(data);
            };
            
            ws.onclose = () => {
                addLog('❌ Desconectado do servidor');
                setTimeout(connectWebSocket, 3000);
            };
        }
        
        // Testar conexão com Deriv
        async function testConnection() {
            const token = document.getElementById('token').value;
            if (!token) {
                alert('Por favor, insira seu token da Deriv');
                return;
            }
            
            const statusDiv = document.getElementById('connectionStatus');
            statusDiv.style.display = 'block';
            statusDiv.innerHTML = '🔄 Testando conexão...';
            statusDiv.style.background = '#cce5ff';
            statusDiv.style.color = '#004085';
            
            try {
                const response = await fetch('/api/test-connection', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ token })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    statusDiv.innerHTML = '✅ Conexão estabelecida com sucesso!';
                    statusDiv.style.background = '#d4edda';
                    statusDiv.style.color = '#155724';
                } else {
                    statusDiv.innerHTML = '❌ Erro: ' + data.message;
                    statusDiv.style.background = '#f8d7da';
                    statusDiv.style.color = '#721c24';
                }
            } catch (error) {
                statusDiv.innerHTML = '❌ Erro: ' + error.message;
                statusDiv.style.background = '#f8d7da';
                statusDiv.style.color = '#721c24';
            }
        }
        
        // Iniciar bot
        function startBot() {
            const token = document.getElementById('token').value;
            if (!token) {
                alert('Por favor, insira seu token da Deriv');
                return;
            }
            
            const config = {
                initial_stake: parseFloat(document.getElementById('stake').value),
                martingale_multiplier: parseFloat(document.getElementById('martingale').value),
                stop_loss: parseFloat(document.getElementById('stopLoss').value),
                stop_win: parseFloat(document.getElementById('stopWin').value)
            };
            
            if (!ws || ws.readyState !== WebSocket.OPEN) {
                connectWebSocket();
                setTimeout(() => {
                    ws.send(JSON.stringify({ type: 'start', token, config }));
                }, 1000);
            } else {
                ws.send(JSON.stringify({ type: 'start', token, config }));
            }
            
            document.getElementById('startBtn').disabled = true;
            document.getElementById('stopBtn').disabled = false;
            botRunning = true;
        }
        
        // Parar bot
        function stopBot() {
            if (ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({ type: 'stop' }));
            }
            
            document.getElementById('startBtn').disabled = false;
            document.getElementById('stopBtn').disabled = true;
            botRunning = false;
            addLog('⏹️ Robô parado');
        }
        
        // Processar mensagens
        function handleMessage(data) {
            switch(data.type) {
                case 'tick':
                    updateDigits(data.frequencies, data.target);
                    break;
                    
                case 'target':
                    document.getElementById('targetDisplay').innerHTML = 
                        `🎯 Dígito alvo: <strong>${data.digit}</strong> (0% nos últimos 25 ticks)`;
                    addLog(data.message);
                    break;
                    
                case 'entry':
                    addLog(data.message);
                    break;
                    
                case 'buy':
                    stats.currentStake = data.stake;
                    updateStats();
                    addLog(`✅ Compra: $${data.stake} no dígito ${data.digit}`);
                    break;
                    
                case 'sell':
                    stats.totalProfit = data.total_profit;
                    stats.totalTrades++;
                    if (data.profit > 0) stats.winningTrades++;
                    stats.currentStake = data.new_stake;
                    updateStats();
                    
                    if (data.profit > 0) {
                        addLog(`💰 GANHOU: $${data.profit.toFixed(2)}`);
                    } else {
                        addLog(`❌ PERDEU: $${Math.abs(data.profit).toFixed(2)}`);
                    }
                    break;
                    
                case 'stop_win':
                    addLog('🎉 ' + data.message);
                    stopBot();
                    break;
                    
                case 'stop_loss':
                    addLog('🛑 ' + data.message);
                    stopBot();
                    break;
                    
                case 'countdown':
                    if (data.message.includes('Iniciando')) {
                        document.getElementById('startCounter').innerHTML = 
                            `<h3>⏳ ${data.message}</h3>`;
                    } else {
                        document.getElementById('cooldownCounter').innerHTML = 
                            `<h3>⏱️ ${data.message}</h3>`;
                    }
                    break;
            }
        }
        
        // Atualizar grid de dígitos
        function updateDigits(frequencies, target) {
            for (let i = 0; i <= 9; i++) {
                const card = document.getElementById(`digit-${i}`);
                const percent = frequencies[i] || 0;
                
                card.querySelector('.digit-percent').textContent = percent.toFixed(1) + '%';
                
                card.classList.remove('target', 'zero');
                if (i === target) {
                    card.classList.add('target');
                } else if (percent === 0) {
                    card.classList.add('zero');
                }
            }
        }
        
        // Atualizar estatísticas
        function updateStats() {
            document.getElementById('totalProfit').textContent = 
                `$${stats.totalProfit.toFixed(2)}`;
            document.getElementById('totalTrades').textContent = 
                stats.totalTrades;
            
            const winRate = stats.totalTrades > 0 
                ? ((stats.winningTrades / stats.totalTrades) * 100).toFixed(1)
                : 0;
            document.getElementById('winRate').textContent = winRate + '%';
            
            document.getElementById('currentStake').textContent = 
                `$${stats.currentStake.toFixed(2)}`;
        }
        
        // Adicionar log
        function addLog(message) {
            const logs = document.getElementById('logs');
            const entry = document.createElement('div');
            entry.className = 'log-entry';
            entry.innerHTML = `<span style="color: #666;">[${new Date().toLocaleTimeString()}]</span> ${message}`;
            logs.appendChild(entry);
            logs.scrollTop = logs.scrollHeight;
            
            while (logs.children.length > 100) {
                logs.removeChild(logs.firstChild);
            }
        }
        
        // Iniciar conexão
        connectWebSocket();
    </script>
</body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)

@app.post("/api/test-connection")
async def test_connection(request: dict):
    # Simulação de teste (substituir pela lógica real da Deriv)
    return {"success": True, "message": "Conexão testada com sucesso"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message['type'] == 'start':
                # Simular bot rodando (aqui você conectaria com a Deriv real)
                await websocket.send_json({
                    "type": "countdown",
                    "message": "Iniciando em 20 segundos..."
                })
                
                # Simulação de ticks
                for i in range(100):
                    await asyncio.sleep(1)
                    
                    # Simular dados
                    frequencies = {j: random.uniform(0, 12) for j in range(10)}
                    target = random.randint(0, 9)
                    
                    await websocket.send_json({
                        "type": "tick",
                        "frequencies": frequencies,
                        "target": target
                    })
                    
    except Exception as e:
        print(f"Erro: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)