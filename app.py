from datetime import datetime, date
from urllib.parse import quote
import os

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "lk-motors-secret-2026")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///lk_motors.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

SHOP_WHATSAPP = "919824781971"


class ServiceBooking(db.Model):
    __tablename__ = "service_bookings"

    id = db.Column(db.Integer, primary_key=True)
    booking_ref = db.Column(db.String(20), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    customer_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False)

    vehicle_category = db.Column(db.String(30), nullable=False)
    vehicle_model = db.Column(db.String(100), nullable=False)
    reg_number = db.Column(db.String(20), nullable=True)

    service_type = db.Column(db.String(80), nullable=False)
    oil_preference = db.Column(db.String(60), nullable=True)
    preferred_date = db.Column(db.String(20), nullable=False)
    time_slot = db.Column(db.String(40), nullable=False)
    notes = db.Column(db.Text, nullable=True)

    status = db.Column(db.String(20), default="Pending", nullable=False)

    def to_whatsapp_message(self):
        lines = [
            "Hi L.K. Motors, I'd like to confirm my service booking:",
            f"*Booking ID:* {self.booking_ref}",
            f"*Name:* {self.customer_name}",
            f"*Phone:* {self.phone}",
            f"*Vehicle:* {self.vehicle_model} ({self.vehicle_category})",
        ]
        if self.reg_number:
            lines.append(f"*Reg No:* {self.reg_number.upper()}")
        lines.append(f"*Service:* {self.service_type}")
        if self.oil_preference:
            lines.append(f"*Oil:* {self.oil_preference}")
        lines.append(f"*Date & Slot:* {self.preferred_date} ({self.time_slot})")
        if self.notes:
            lines.append(f"*Issue/Notes:* {self.notes}")
        return "\n".join(lines)


with app.app_context():
    db.create_all()


def generate_booking_ref():
    last = ServiceBooking.query.order_by(ServiceBooking.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    return f"LK-{datetime.now().year}-{next_num:04d}"


@app.route("/", methods=["GET", "POST"])
def book():
    if request.method == "POST":
        customer_name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        vehicle_category = request.form.get("category", "Scooter").strip()
        vehicle_model = request.form.get("vehicle", "").strip()
        reg_number = request.form.get("reg_number", "").strip().upper()
        service_type = request.form.get("service", "").strip()
        oil_preference = request.form.get("oil_preference", "").strip()
        preferred_date = request.form.get("date", "").strip()
        time_slot = request.form.get("slot", "").strip()
        notes = request.form.get("notes", "").strip()

        if not (customer_name and phone and vehicle_model and preferred_date and time_slot):
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("book"))

        booking = ServiceBooking(
            booking_ref=generate_booking_ref(),
            customer_name=customer_name,
            phone=phone,
            vehicle_category=vehicle_category,
            vehicle_model=vehicle_model,
            reg_number=reg_number,
            service_type=service_type,
            oil_preference=oil_preference,
            preferred_date=preferred_date,
            time_slot=time_slot,
            notes=notes,
        )
        db.session.add(booking)
        db.session.commit()

        wa_url = f"https://wa.me/{SHOP_WHATSAPP}?text={quote(booking.to_whatsapp_message())}"
        return redirect(wa_url)

    today = date.today().isoformat()
    return render_template("index.html", today=today)


@app.route("/admin")
def admin():
    status_filter = request.args.get("status", "All")
    query = ServiceBooking.query.order_by(ServiceBooking.created_at.desc())
    if status_filter != "All":
        query = query.filter_by(status=status_filter)
    bookings = query.all()
    return render_template("admin.html", bookings=bookings, status_filter=status_filter)


@app.route("/admin/update/<int:booking_id>", methods=["POST"])
def update_status(booking_id):
    booking = ServiceBooking.query.get_or_404(booking_id)
    new_status = request.form.get("status", "Pending")
    if new_status in ["Pending", "Confirmed", "In Progress", "Completed", "Cancelled"]:
        booking.status = new_status
        db.session.commit()
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)
