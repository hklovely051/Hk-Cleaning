import os
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "hk_cleaning_secret_9988")

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "hkclean123")

supabase: Client = None
if SUPABASE_URL and SUPABASE_KEY:
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/book", methods=["POST"])
def create_booking():
    if not supabase:
        return jsonify({"success": False, "error": "Database not connected"}), 500
    
    data = request.json
    try:
        booking_data = {
            "customer_name": data.get("customer_name"),
            "phone": data.get("phone"),
            "email": data.get("email", ""),
            "address": data.get("address"),
            "service_type": data.get("service_type"),
            "bedrooms": int(data.get("bedrooms", 1)),
            "bathrooms": int(data.get("bathrooms", 1)),
            "frequency": data.get("frequency"),
            "booking_date": data.get("booking_date"),
            "time_slot": data.get("time_slot"),
            "total_price": float(data.get("total_price", 0)),
            "notes": data.get("notes", ""),
            "status": "Pending"
        }
        supabase.table("cleaning_bookings").insert(booking_data).execute()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin"))
        else:
            error = "Wrong password! Try again."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("login"))

@app.route("/admin")
def admin():
    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))
    
    bookings = []
    total_revenue = 0
    pending_count = 0
    
    if supabase:
        res = supabase.table("cleaning_bookings").select("*").order("created_at", desc=True).execute()
        bookings = res.data or []
        for b in bookings:
            if b.get("status") == "Completed":
                total_revenue += float(b.get("total_price", 0))
            if b.get("status") == "Pending":
                pending_count += 1

    return render_template("admin.html", bookings=bookings, total_revenue=total_revenue, pending_count=pending_count)

@app.route("/api/update_status", methods=["POST"])
def update_status():
    if not session.get("admin_logged_in"):
        return jsonify({"success": False}), 401
    
    data = request.json
    booking_id = data.get("id")
    new_status = data.get("status")
    
    if supabase and booking_id:
        supabase.table("cleaning_bookings").update({"status": new_status}).eq("id", booking_id).execute()
        return jsonify({"success": True})
    return jsonify({"success": False}), 400

if __name__ == "__main__":
    app.run(debug=True)
