import os
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from flask import Flask, Response, flash, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename

from models import Listing, ListingImage, db
from services.feeds import build_avito_feed, build_kufar_feed

load_dotenv()

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///autopost.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

    db.init_app(app)

    with app.app_context():
        db.create_all()
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    register_routes(app)
    return app


def allowed_image(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def save_images(files, listing: Listing) -> None:
    for file in files:
        if not file or not file.filename:
            continue
        if not allowed_image(file.filename):
            continue

        safe_name = secure_filename(file.filename)
        extension = safe_name.rsplit(".", 1)[1].lower()
        final_name = f"{uuid4().hex}.{extension}"
        final_path = UPLOAD_DIR / final_name
        file.save(final_path)

        image = ListingImage(
            listing_id=listing.id,
            image_path=f"/static/uploads/{final_name}",
        )
        db.session.add(image)


def checkbox_value(name: str) -> bool:
    return request.form.get(name) == "on"


def register_routes(app: Flask) -> None:
    @app.route("/")
    def index():
        return redirect(url_for("admin_listings"))

    @app.route("/health")
    def health():
        return {"status": "ok"}

    @app.route("/admin/listings")
    def admin_listings():
        listings = Listing.query.order_by(Listing.created_at.desc()).all()
        return render_template("admin/listings.html", listings=listings)

    @app.route("/admin/listings/create", methods=["GET", "POST"])
    def create_listing():
        if request.method == "POST":
            try:
                listing = Listing(
                    title=request.form["title"].strip(),
                    description=request.form["description"].strip(),
                    price=int(request.form["price"]),
                    currency=request.form.get("currency", "RUB").strip() or "RUB",
                    city=request.form["city"].strip(),
                    address=request.form["address"].strip(),
                    phone=request.form["phone"].strip(),
                    condition=request.form.get("condition", "Б/у").strip() or "Б/у",
                    avito_category=request.form.get("avito_category", "").strip() or None,
                    kufar_category=request.form.get("kufar_category", "").strip() or None,
                    kufar_region=request.form.get("kufar_region", "").strip() or None,
                    export_to_avito=checkbox_value("export_to_avito"),
                    export_to_kufar=checkbox_value("export_to_kufar"),
                    is_active=checkbox_value("is_active"),
                )
                db.session.add(listing)
                db.session.commit()

                save_images(request.files.getlist("images"), listing)
                db.session.commit()

                flash("Объявление создано", "success")
                return redirect(url_for("admin_listings"))
            except Exception as exc:
                db.session.rollback()
                flash(f"Ошибка: {exc}", "error")

        return render_template("admin/form.html", listing=None)

    @app.route("/admin/listings/<int:listing_id>/edit", methods=["GET", "POST"])
    def edit_listing(listing_id: int):
        listing = Listing.query.get_or_404(listing_id)

        if request.method == "POST":
            try:
                listing.title = request.form["title"].strip()
                listing.description = request.form["description"].strip()
                listing.price = int(request.form["price"])
                listing.currency = request.form.get("currency", "RUB").strip() or "RUB"
                listing.city = request.form["city"].strip()
                listing.address = request.form["address"].strip()
                listing.phone = request.form["phone"].strip()
                listing.condition = request.form.get("condition", "Б/у").strip() or "Б/у"
                listing.avito_category = request.form.get("avito_category", "").strip() or None
                listing.kufar_category = request.form.get("kufar_category", "").strip() or None
                listing.kufar_region = request.form.get("kufar_region", "").strip() or None
                listing.export_to_avito = checkbox_value("export_to_avito")
                listing.export_to_kufar = checkbox_value("export_to_kufar")
                listing.is_active = checkbox_value("is_active")

                save_images(request.files.getlist("images"), listing)
                db.session.commit()

                flash("Объявление обновлено", "success")
                return redirect(url_for("admin_listings"))
            except Exception as exc:
                db.session.rollback()
                flash(f"Ошибка: {exc}", "error")

        return render_template("admin/form.html", listing=listing)

    @app.route("/admin/listings/<int:listing_id>/toggle", methods=["POST"])
    def toggle_listing(listing_id: int):
        listing = Listing.query.get_or_404(listing_id)
        listing.is_active = not listing.is_active
        db.session.commit()
        return redirect(url_for("admin_listings"))

    @app.route("/admin/listings/<int:listing_id>/delete", methods=["POST"])
    def delete_listing(listing_id: int):
        listing = Listing.query.get_or_404(listing_id)
        db.session.delete(listing)
        db.session.commit()
        flash("Объявление удалено", "success")
        return redirect(url_for("admin_listings"))

    @app.route("/feeds/avito.xml")
    def avito_feed():
        public_base_url = os.getenv("PUBLIC_BASE_URL", request.url_root.rstrip("/"))
        listings = Listing.query.filter_by(is_active=True, export_to_avito=True).all()
        xml = build_avito_feed(listings, public_base_url)
        return Response(xml, mimetype="application/xml; charset=utf-8")

    @app.route("/feeds/kufar.xml")
    def kufar_feed():
        public_base_url = os.getenv("PUBLIC_BASE_URL", request.url_root.rstrip("/"))
        listings = Listing.query.filter_by(is_active=True, export_to_kufar=True).all()
        xml = build_kufar_feed(listings, public_base_url)
        return Response(xml, mimetype="application/xml; charset=utf-8")


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
