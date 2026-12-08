"""Small Flask API used by the FitByte Flutter app.

POST /recommend  -> ranked opportunities for an athlete
GET  /health     -> simple check that the service is running
"""
from flask import Flask, jsonify, request

from scoring import ValidationError, recommend

app = Flask(__name__)
MAX_LIMIT = 50


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/recommend")
def recommend_endpoint():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "Send a JSON body"}), 400
    if "athlete" not in body or "opportunities" not in body:
        return jsonify({"error": "Body needs 'athlete' and 'opportunities'"}), 400

    limit = body.get("limit", 10)
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_LIMIT:
        return jsonify({"error": f"limit must be a whole number from 1 to {MAX_LIMIT}"}), 400

    try:
        results = recommend(body["athlete"], body["opportunities"],
                            applied_ids=body.get("applied_ids"), limit=limit)
    except ValidationError as err:
        return jsonify({"error": str(err)}), 400
    return jsonify({"count": len(results), "recommendations": results})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
