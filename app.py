from flask import Flask, render_template_string, request, redirect
import yfinance as yf
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import os  

app = Flask(__name__)


carteira_df = pd.DataFrame(columns=["Ação", "Tipo", "Data", "Quantidade", "Preço"])

empresas = {
    "BBAS3": "Banco do Brasil",
    "PETR4": "Petrobras",
    "VALE3": "Vale",
    "ABEV3": "Ambev",
    "EGIE3": "Engie Brasil"
}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <title>Simulador de Ações 💹</title>
    <link rel="icon" href="{{ url_for('static', filename='images/favicon.ico') }}" type="image/x-icon">
    <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&display=swap" rel="stylesheet">
    <style>
        body {
            font-family: 'Roboto', sans-serif;
            background: linear-gradient(135deg, #4e73df, #1d63a6);
            padding: 20px;
            color: white;
            margin: 0;
            box-sizing: border-box;
        }

        h1 {
            font-size: 2rem;
            font-weight: bold;
            color: white;
            text-align: center;
            margin-bottom: 20px;
        }

        .form-container {
            background: rgba(255, 255, 255, 0.9);
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }

        label {
            font-weight: bold;
            margin-top: 10px;
            display: block;
        }

        input, select, button {
            width: 100%;
            padding: 12px;
            margin: 8px 0 12px;
            border-radius: 5px;
            border: 1px solid #ccc;
        }

        button {
            background-color: #007bff;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 8px;
            font-size: 1rem;
            cursor: pointer;
            transition: background-color 0.3s, transform 0.3s;
        }

        button:hover {
            background-color: #0056b3;
            transform: scale(1.05);
        }

        button:active {
            transform: scale(1);
        }

        .resultado {
            margin-top: 20px;
        }

        .res-block {
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
            transition: transform 0.3s, box-shadow 0.3s;
        }

        .res-block:hover {
            transform: translateY(-10px);
            box-shadow: 0 6px 12px rgba(0, 0, 0, 0.2);
        }

        .res-block h3 {
            font-size: 1.25rem;
            font-weight: bold;
            color: #333;
        }

        .res-block p {
            margin: 5px 0;
            font-size: 1rem;
            color: #555;
        }

        @media (max-width: 768px) {
            body {
                padding: 10px;
            }

            h1 {
                font-size: 1.5rem;
                margin-bottom: 15px;
            }

            .form-container, .resultado {
                margin-bottom: 15px;
            }

            .form-container input, .form-container select, .form-container button {
                padding: 10px;
            }

            .res-block {
                padding: 15px;
            }

            .res-block h3 {
                font-size: 1.1rem;
            }

            .res-block p {
                font-size: 0.9rem;
            }
        }

        @media (max-width: 480px) {
            h1 {
                font-size: 1.3rem;
                margin-bottom: 10px;
            }

            .form-container, .resultado {
                padding: 15px;
            }

            .form-container input, .form-container select, .form-container button {
                padding: 10px;
                font-size: 0.9rem;
            }

            .res-block {
                padding: 12px;
            }

            .res-block h3 {
                font-size: 1rem;
            }

            .res-block p {
                font-size: 0.85rem;
            }
        }

        .loader {
            border: 8px solid #f3f3f3;
            border-top: 8px solid #3498db;
            border-radius: 50%;
            width: 50px;
            height: 50px;
            animation: spin 2s linear infinite;
            margin: 0 auto;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        ::-webkit-scrollbar {
            width: 10px;
        }

        ::-webkit-scrollbar-thumb {
            background: #3498db;
            border-radius: 10px;
        }

        ::-webkit-scrollbar-thumb:hover {
            background: #2980b9;
        }
    </style>
</head>
<body>
    <h1>Simulador de Ações x Renda Fixa 📈</h1>

    <div class="form-container">
        <form method="POST" action="/registrar">
            <label>Ação :</label>
            <select name="acao">
                {% for k,v in empresas.items() %}
                <option value="{{k}}">{{v}} ({{k}})</option>
                {% endfor %}
            </select>

            <label>Tipo :</label>
            <select name="tipo">
                <option value="compra">Compra </option>
                <option value="venda">Venda </option>
            </select>

            <label>Data  (dd/mm/aaaa):</label>
            <input type="text" name="data" required placeholder="dd/mm/aaaa">

            <label>Quantidade :</label>
            <input type="number" name="qtd" required value="10">

            <button type="submit">Registrar </button>
        </form>
    </div>

    <div class="form-container">
        <form method="GET" action="/resultado">
            <label>Data final  (dd/mm/aaaa):</label>
            <input type="text" name="data_final" required placeholder="dd/mm/aaaa" value="{{hoje}}">
            <button type="submit">Mostrar Resultado </button>
        </form>
    </div>

    <div class="form-container">
        <form method="POST" action="/reiniciar">
            <button type="submit">Reiniciar Histórico </button>
        </form>
    </div>

    {% if resultados %}
    <div class="resultado">
        {% for r in resultados %}
            <div class="res-block">
                <h3>{{ r['Empresa'] }} ({{ r['Ação'] }})</h3>
                <p><strong>Ações:</strong> {{ r['Ações'] }}</p>
                <p><strong>Preço Inicial:</strong> R$ {{ r['Preço Inicial'] }}</p>
                <p><strong>Data Inicial:</strong> {{ r['Data Inicial'] }}</p>
                <p><strong>Preço Final:</strong> R$ {{ r['Preço Final'] }}</p>
                <p><strong>Data Final:</strong> {{ r['Data Final'] }}</p>
                <p><strong>Mercado:</strong> R$ {{ r['Mercado (R$)'] }}</p>
                <p><strong>Dividendos:</strong> R$ {{ r['Dividendos (R$)'] }}</p>
                <p><strong>Total:</strong> R$ {{ r['Total (R$)'] }}</p>
                <p><strong>Investido:</strong> R$ {{ r['Investido (R$)'] }}</p>
                <p><strong>Lucro:</strong> R$ {{ r['Lucro (R$)'] }}</p>
                <p><strong>Rentabilidade:</strong> {{ r['Rentab. (%)'] }}%</p>
                <p><strong>Renda Fixa (100% CDI):</strong> R$ {{ r['Renda Fixa (R$)'] }}</p>
                <p><strong>Diferença Rentabilidade (R$):</strong> R$ {{ r['Diferença (R$)'] }}</p>
                <p><strong>Diferença Rentabilidade (%):</strong> R$ {{ r['Diferença (%)'] }}%</p>
            </div>
        {% endfor %}
    </div>
    {% endif %}
</body>
</html>



def buscar_preco(ticker, data):
    try:
        data_base = datetime.strptime(data, "%Y-%m-%d")
        for _ in range(15):
            if data_base.weekday() >= 5:
                data_base += timedelta(days=1)
                continue
            proximo = (data_base + timedelta(days=1)).strftime("%Y-%m-%d")
            df = yf.Ticker(ticker + ".SA").history(start=data_base.strftime("%Y-%m-%d"), end=proximo)
            if not df.empty:
                return round(df['Close'].iloc[0], 2)
            data_base += timedelta(days=1)
    except:
        return None
    return None

def buscar_dividendos(ticker, inicio, fim):
    try:
        divs = yf.Ticker(ticker + ".SA").dividends
        periodo = divs[(divs.index >= inicio) & (divs.index <= fim)]
        return periodo.sum()
    except:
        return 0

@app.route("/", methods=["GET"])
def index():
    hoje = datetime.today().strftime("%d/%m/%Y")
    return render_template_string(HTML_TEMPLATE, empresas=empresas, resultados=None, hoje=hoje)

@app.route("/registrar", methods=["POST"])
def registrar():
    global carteira_df
    acao = request.form["acao"]
    tipo = request.form["tipo"]
    data = datetime.strptime(request.form["data"], "%d/%m/%Y").strftime("%Y-%m-%d")
    qtd = int(request.form["qtd"])
    preco = buscar_preco(acao, data)

    if preco:
        nova = pd.DataFrame([{
            "Ação": acao,
            "Tipo": tipo,
            "Data": data,
            "Quantidade": qtd,
            "Preço": preco
        }])
        carteira_df = pd.concat([carteira_df, nova], ignore_index=True)

    return redirect("/")

@app.route("/resultado", methods=["GET"])
def resultado():
    global carteira_df
    data_final = datetime.strptime(request.args["data_final"], "%d/%m/%Y").strftime("%Y-%m-%d")
    resultados = []

    for acao in carteira_df["Ação"].unique():
        df_acao = carteira_df[carteira_df["Ação"] == acao]
        if df_acao.empty:
            continue

        acoes = 0
        investido = 0.0
        data_inicio = df_acao["Data"].iloc[0]
        preco_inicial = df_acao["Preço"].iloc[0]  # Preço na data de compra

        for _, row in df_acao.iterrows():
            valor = row["Quantidade"] * row["Preço"]
            if row["Tipo"] == "compra":
                acoes += row["Quantidade"]
                investido += valor
            else:
                acoes -= row["Quantidade"]
                investido -= valor

        preco_final = buscar_preco(acao, data_final)
        if preco_final is None:
            continue

        mercado = acoes * preco_final
        dividendos = buscar_dividendos(acao, data_inicio, data_final) * acoes
        total = mercado + dividendos
        lucro = total - investido
        dias = (datetime.strptime(data_final, "%Y-%m-%d") - datetime.strptime(data_inicio, "%Y-%m-%d")).days
        rf = investido * np.power(1.00026, dias)
        rentab = round((total / investido - 1) * 100, 2) if investido else 0
        dif = round(((total / rf) - 1) * 100, 2) if rf else 0
        dif_valor = total - rf

        resultados.append({
            "Empresa": empresas[acao],
            "Ação": acao,
            "Preço Inicial": preco_inicial,
            "Preço Final": preco_final,
            "Data Inicial": datetime.strptime(data_inicio, "%Y-%m-%d").strftime("%d/%m/%Y"),
            "Data Final": datetime.strptime(data_final, "%Y-%m-%d").strftime("%d/%m/%Y"),
            "Ações": acoes,
            "Mercado (R$)": round(mercado, 2),
            "Dividendos (R$)": round(dividendos, 2),
            "Total (R$)": round(total, 2),
            "Investido (R$)": round(investido, 2),
            "Lucro (R$)": round(lucro, 2),
            "Rentab. (%)": rentab,
            "Renda Fixa (R$)": round(rf, 2),
            "Diferença (R$)": round(dif_valor, 2),
            "Diferença (%)": dif
        })

    hoje = datetime.today().strftime("%d/%m/%Y")
    return render_template_string(HTML_TEMPLATE, empresas=empresas, resultados=resultados, hoje=hoje)

@app.route("/reiniciar", methods=["POST"])
def reiniciar():
    global carteira_df
    carteira_df = pd.DataFrame(columns=["Ação", "Tipo", "Data", "Quantidade", "Preço"])
    return redirect("/")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))  
    app.run(host="0.0.0.0", port=port, debug=True)  
