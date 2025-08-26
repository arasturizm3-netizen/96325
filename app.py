from flask import Flask, request, jsonify
import requests
import logging
from werkzeug.exceptions import BadRequest
from typing import Optional

# Flask uygulaması
app = Flask(__name__)

# Loglama ayarları
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sabitler
BASE_URL = "https://api-coreprod-cluster6.obus.com.tr/api/web/getjourneyticketlist"
TOKEN = "J07ybbhXwicJBiFP3LZzmce49vE4AM0jBWViUMgfiuA="

@app.route("/")
def index():
    return "✅ GPT API sunucusu çalışıyor."

@app.route("/getSalesAndRefunds", methods=["POST"])
def get_sales_and_refunds_summary():
    try:
        # JSON beklenip beklenmediği kontrolü
        if not request.is_json:
            raise BadRequest("İçerik tipi 'application/json' olmalıdır.")

        payload = request.get_json(force=True)

        # Zorunlu alanlar kontrolü
        start: Optional[str] = payload.get("startDate")
        end: Optional[str] = payload.get("endDate")

        if not start or not end:
            raise BadRequest("startDate ve endDate alanları zorunludur.")

        # İstek başlıkları ve gövdesi
        headers = {
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json"
        }

        body = {
            "start_date": start,
            "end_date": end,
            "partner_id": 2006,
            "branch_id": 37,
            "user_id": 330
        }

        # Gerçek API’ye istek gönder
        response = requests.post(BASE_URL, headers=headers, json=body, timeout=15)

        logger.info(f"API yanıt kodu: {response.status_code}")

        if response.status_code != 200:
            return jsonify({
                "success": False,
                "error": "Gerçek API'den geçerli bir yanıt alınamadı.",
                "status_code": response.status_code,
                "response_text": response.text
            }), 502  # 502 = Bad Gateway

        response_data = response.json()
        records = response_data.get("data") or []

        # Satış ve iade hesaplama
        total_sales = sum(item.get("sales", 0) for item in records)
        total_refunds = sum(item.get("refunds", 0) for item in records)
        net_revenue = total_sales - total_refunds

        return jsonify({
            "success": True,
            "startDate": start,
            "endDate": end,
            "totalSales": total_sales,
            "totalRefunds": total_refunds,
            "netRevenue": net_revenue,
            "recordCount": len(records),
            # Geliştiriciler için ham veri (prod'da kaldırılabilir)
            "rawData": response_data  
        })

    except BadRequest as e:
        logger.warning(f"👮 Hatalı istek: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 400

    except requests.Timeout:
        logger.error("⏳ API isteği zaman aşımına uğradı.")
        return jsonify({"success": False, "error": "API isteği zaman aşımına uğradı."}), 504

    except Exception as e:
        logger.exception("❌ Beklenmedik hata oluştu:")
        return jsonify({"success": False, "error": str(e)}), 500
