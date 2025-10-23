# api.py
from flask import Flask, jsonify
from flask_cors import CORS
from analysis_service import fetch_and_analyze_costs

app = Flask(__name__)
# CORS permite que seu app Flutter (de http://localhost) acesse esta API
CORS(app)

@app.route('/api/analise-custos/<license_id>')
def get_analise_custos(license_id):
    """
    Endpoint que o Flutter irá chamar.
    """
    if not license_id:
        return jsonify({"error": "ID da licença é obrigatório"}), 400
    
    resultados = fetch_and_analyze_costs(license_id)
    return jsonify(resultados)

if __name__ == '__main__':
    # Roda a API na sua máquina local na porta 5000
    app.run(debug=True, port=5000)