from datetime import datetime
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class Listing(db.Model):
    __tablename__ = "listings"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="RUB")
    city = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    condition = db.Column(db.String(80), nullable=False, default="Б/у")

    # Эти поля нужно заменить на реальные значения из документации/кабинетов площадок.
    avito_category = db.Column(db.String(160), nullable=True)
    kufar_category = db.Column(db.String(160), nullable=True)
    kufar_region = db.Column(db.String(160), nullable=True)

    export_to_avito = db.Column(db.Boolean, nullable=False, default=True)
    export_to_kufar = db.Column(db.Boolean, nullable=False, default=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    images = db.relationship("ListingImage", backref="listing", cascade="all, delete-orphan", lazy=True)


class ListingImage(db.Model):
    __tablename__ = "listing_images"

    id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listings.id"), nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class PlatformStatus(db.Model):
    __tablename__ = "platform_statuses"

    id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listings.id"), nullable=False)
    platform = db.Column(db.String(50), nullable=False)
    external_id = db.Column(db.String(120), nullable=True)
    status = db.Column(db.String(80), nullable=False, default="new")
    error_message = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
