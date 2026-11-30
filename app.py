from flask import Flask, request, jsonify, render_template
from model.predictor import predict_temperature, predict_weekly, get_hotspot_analysis
from data.cities import INDIAN_CITIES

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html", cities=sorted(INDIAN_CITIES.keys()))


@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}
    city = data.get("city", "").strip()
    if city not in INDIAN_CITIES:
        return jsonify({"error": "City not found"}), 404
    result = predict_temperature(city)
    return jsonify(result)


@app.route("/weekly", methods=["POST"])
def weekly():
    data = request.get_json(silent=True) or {}
    city = data.get("city", "").strip()
    if city not in INDIAN_CITIES:
        return jsonify({"error": "City not found"}), 404
    result = predict_weekly(city)
    return jsonify(result)


@app.route("/hotspots")
def hotspots():
    return jsonify(get_hotspot_analysis())


if __name__ == "__main__":
    app.run(debug=True)
