
from datetime import datetime, date
from io import BytesIO
import secrets
from sqlalchemy import inspect, text, or_, cast, String
from urllib.parse import urlencode

import qrcode
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_file,
    jsonify,
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text, or_, cast, String


# =========================================================
# 1. APPLICATION SETUP
# =========================================================

app = Flask(__name__)
app.config["SECRET_KEY"] = "laundrycare-mini-project-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///laundry.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# =========================================================
# 2. UPI PAYMENT CONFIGURATION
# =========================================================

UPI_ID = "gauri.thamattoor@okaxis"
UPI_BUSINESS_NAME = "LaundryOS"


# =========================================================
# 3. OPTIONS AND PRICING
# =========================================================

STATUSES = [
    "Received",
    "Sorting",
    "Washing",
    "Ironing",
    "Quality Check",
    "Ready for Delivery",
    "Handed Over",
    "Cancelled",
]

SERVICES = [
    "Wash & Fold",
    "Wash & Iron",
    "Premium Laundry",
    "Ironing",
    "Dry Cleaning",
]

MATERIALS = [
    "Cotton",
    "Silk",
    "Denim",
    "Velvet",
    "Mixed",
    "Wool",
    "Other",
]

CATEGORIES = ["Garments", "Shoes", "Home"]

GARMENTS = {
    "Garments": [
        "Shirt-Men", "Shirt-Women",
        "T-shirt", "Blazer", "Tuxedo",
        "Kurta-Long", "Kurta-Short", "Suit",
        "Pant-Denim-Men", "Pant-Formal-Men", "Pant-Men",
        "Shorts-Men", "Jacket",
        "Top", "Kurti", "Churidar",
        "Lehenga", "Saree", "Half saree",
        "Jacket-Women", "Pant-Women",
        "Pant-Denim-Women", "Shorts-Women",
        "Dress", "Salwar", "Shawl",
    ],

    "Shoes": [
        "Sports shoes", "Sneakers", "Canvas shoes",
        "Leather shoes", "Suede leather shoes",
        "Velvet shoes", "Boots",
    ],

    "Home": [
        "Blanket - Single", "Blanket - Double",
        "Bedsheet", "Quilt", "Carpet", "Rug",
        "Table cloth", "Curtain", "Toys", "Bags",
    ],
}

IRONING_PRICES = {
    "Shirt": 55, "T-shirt": 55, "Top": 55,
    "Denim pant": 65, "Formal pant": 65, "Pant": 65,
    "Shorts": 65, "Blazer": 95, "Jacket": 95,
    "Tuxedo": 215, "Suit": 215, "Long kurta": 55,
    "Short kurta": 55, "Kurti": 55, "Churidar": 55,
    "Salwar": 55, "Saree": 85, "Half saree": 85,
    "Dress": 110, "Lehenga": 190, "Shawl": 75,
}

DRY_CLEANING_PRICES = {
    "Shirt": 95, "T-shirt": 95, "Top": 95,
    "Denim pant": 95, "Formal pant": 95, "Pant": 95,
    "Shorts": 95, "Blazer": 215, "Jacket": 215,
    "Tuxedo": 375, "Suit": 375, "Long kurta": 125,
    "Short kurta": 125, "Kurti": 125, "Churidar": 125,
    "Salwar": 125, "Saree": 200, "Half saree": 200,
    "Dress": 200, "Lehenga": 750, "Shawl": 150,
    "Sports shoes": 200, "Sneakers": 200,
    "Canvas shoes": 200, "Leather shoes": 250,
    "Suede leather shoes": 300, "Velvet shoes": 250,
    "Boots": 300, "Blanket - Single": 250,
    "Blanket - Double": 450, "Bedsheet": 150,
    "Quilt": 350, "Carpet": 300, "Rug": 250,
    "Table cloth": 150, "Curtain": 225,
    "Toys": 150, "Bags": 200,
}

SERVICE_RATES = {
    "Wash & Fold": 120,
    "Wash & Iron": 130,
    "Premium Laundry": 200,
}

EXPRESS_CHARGE = 100


def get_service_price(service, category, item):
    
    price_aliases = {
        "Shirt-Men": "Shirt",
        "Shirt-Women": "Shirt",
        "Pant-Denim-Men": "Denim pant",
        "Pant-Denim-Women": "Denim pant",
        "Pant-Formal-Men": "Formal pant",
        "Pant-Men": "Pant",
        "Pant-Women": "Pant",
        "Shorts-Men": "Shorts",
        "Shorts-Women": "Shorts",
        "Kurta-Long": "Long kurta",
        "Kurta-Short": "Short kurta",
        "Jacket-Women": "Jacket",
    }

    price_item = price_aliases.get(item, item)

    if service in SERVICE_RATES:
        return "kg", SERVICE_RATES[service]

    if service == "Ironing":
        return "piece", IRONING_PRICES.get(price_item, 55)

    if service == "Dry Cleaning":
        return "piece", DRY_CLEANING_PRICES.get(price_item, 150)

    return "piece", 1

# =========================================================
# GARMENT TAG IDENTIFICATION SYSTEM
# =========================================================

SERVICE_CODES = {
    "Wash & Fold": "WF",
    "Wash & Iron": "WI",
    "Premium Laundry": "PL",
    "Ironing": "IR",
    "Dry Cleaning": "DC",
}


def generate_garment_tag(order, piece_number, total_pieces):
    service_code = SERVICE_CODES.get(order.service, "OT")

    return (
        f"LC-{service_code}-"
        f"{order.id:05d}-"
        f"{piece_number:02d}/{total_pieces:02d}"
    )


# =========================================================
# 4. DATABASE MODELS
# =========================================================

class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.Text, default="")

    orders = db.relationship(
        "LaundryOrder",
        backref="customer",
        lazy=True,
    )


class LaundryOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customer.id"),
        nullable=False,
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.now,
        nullable=False,
    )

    pricing_type = db.Column(db.String(20), default="piece")

    # For per-kg orders, quantity stores weight in kg.
    # For per-piece orders, quantity stores piece count.
    quantity = db.Column(db.Float, nullable=False, default=1)

    # Stores the garment count separately for per-kg orders.
    piece_count = db.Column(db.Integer, nullable=True)

    rate = db.Column(db.Float, nullable=False, default=0)

    # Billing and discount details
    subtotal = db.Column(db.Float, nullable=False, default=0)
    discount_type = db.Column(db.String(20), default="none")
    discount_value = db.Column(db.Float, nullable=False, default=0)
    discount_amount = db.Column(db.Float, nullable=False, default=0)

    # Final amount after discount and express charges
    total = db.Column(db.Float, nullable=False, default=0)

    payment_method = db.Column(db.String(30), default="Cash")
    payment_status = db.Column(db.String(30), default="Pending")
    status = db.Column(db.String(50), default="Received")

    garment_names = db.Column(db.Text, default="")
    damage_notes = db.Column(db.Text, default="")
    special_instructions = db.Column(db.Text, default="")
    due_date = db.Column(db.Date, nullable=True)

    service = db.Column(db.String(80), default="Wash & Iron")
    garment_category = db.Column(db.String(50), default="")
    garment_item = db.Column(db.String(100), default="")
    material = db.Column(db.String(50), default="")
    express_service = db.Column(db.Boolean, default=False)
    # Add-on services
    starching = db.Column(db.Boolean, default=False)
    hanger = db.Column(db.Boolean, default=False)
    extra_packaging = db.Column(db.Boolean, default=False)

    garments = db.relationship(
        "Garment",
        backref="order",
        lazy=True,
        cascade="all, delete-orphan",
    )


class Garment(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("laundry_order.id"),
        nullable=False,
    )

    name = db.Column(db.String(120), nullable=False)
    tag_code = db.Column(db.String(80), unique=True, nullable=False)
    damage_notes = db.Column(db.Text, default="")
    rack_location = db.Column(db.String(50), default="")


class InventoryItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    quantity = db.Column(db.Float, default=0)
    unit = db.Column(db.String(30), default="units")
    minimum_stock = db.Column(db.Float, default=5)


class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(120), nullable=False)
    details = db.Column(db.Text, default="")
    created_at = db.Column(
        db.DateTime,
        default=datetime.now,
        nullable=False,
    )


# =========================================================
# 5. DATABASE MIGRATION
# =========================================================

def migrate_database():
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()

    if "laundry_order" in tables:
        columns = {
            column["name"]
            for column in inspector.get_columns("laundry_order")
        }

        migrations = {
            "due_date": "DATE",
            "service": "VARCHAR(80) DEFAULT 'Wash & Iron'",
            "garment_category": "VARCHAR(50) DEFAULT ''",
            "garment_item": "VARCHAR(100) DEFAULT ''",
            "material": "VARCHAR(50) DEFAULT ''",
            "express_service": "BOOLEAN DEFAULT 0",
            "piece_count": "INTEGER",
            # ADD-ON SERVICE COLUMNS
            "starching": "BOOLEAN DEFAULT 0",
            "hanger": "BOOLEAN DEFAULT 0",
            "extra_packaging": "BOOLEAN DEFAULT 0",

            # DISCOUNT AND BILLING COLUMNS
            "subtotal": "FLOAT DEFAULT 0",
            "discount_type": "VARCHAR(20) DEFAULT 'none'",
            "discount_value": "FLOAT DEFAULT 0",
            "discount_amount": "FLOAT DEFAULT 0",
        }

        with db.engine.begin() as connection:

            for column_name, definition in migrations.items():

                if column_name not in columns:
                    connection.execute(
                        text(
                            f"ALTER TABLE laundry_order "
                            f"ADD COLUMN {column_name} {definition}"
                        )
                    )

            # Preserve the original total for existing orders.
            connection.execute(
                text("""
                    UPDATE laundry_order
                    SET subtotal = total
                    WHERE subtotal = 0
                """)
            )

    # GARMENT TABLE MIGRATION
    inspector = inspect(db.engine)

    if "garment" in inspector.get_table_names():

        columns = {
            column["name"]
            for column in inspector.get_columns("garment")
        }

        if "rack_location" not in columns:

            with db.engine.begin() as connection:
                connection.execute(
                    text(
                        "ALTER TABLE garment "
                        "ADD COLUMN rack_location VARCHAR(50) DEFAULT ''"
                    )
                )


with app.app_context():
    db.create_all()
    migrate_database()



# =========================================================
# 6. ACTIVITY AND RACK HELPERS
# =========================================================

def record_activity(action, details):
    db.session.add(
        Activity(
            action=action,
            details=details,
        )
    )


def release_order_rack_locations(order):
    for garment in order.garments:
        garment.rack_location = ""

# =========================================================
# 7. DASHBOARD
# =========================================================

@app.route("/")
def dashboard():
    today = date.today()

    today_orders = LaundryOrder.query.filter(
        db.func.date(LaundryOrder.created_at) == today.isoformat()
    ).all()

    workflow = []

    for status_name in STATUSES:
        workflow.append({
            "name": status_name,
            "count": LaundryOrder.query.filter_by(
                status=status_name
            ).count(),
        })

    max_workflow_count = max(
        [stage["count"] for stage in workflow] + [1]
    )

    recent_orders = (
        LaundryOrder.query
        .order_by(LaundryOrder.created_at.desc())
        .limit(5)
        .all()
    )

    low_stock = InventoryItem.query.filter(
        InventoryItem.quantity <= InventoryItem.minimum_stock
    ).all()

    recent_activities = (
        Activity.query
        .order_by(Activity.created_at.desc())
        .limit(8)
        .all()
    )

    pending_payments = sum(
        order.total
        for order in LaundryOrder.query.filter_by(
            payment_status="Pending"
        ).all()
    )

    revenue_today = sum(
        order.total
        for order in today_orders
        if order.payment_status == "Paid"
    )

    ready_for_pickup = LaundryOrder.query.filter_by(
        status="Ready for Delivery"
    ).count()

    total_revenue = db.session.query(
        db.func.coalesce(db.func.sum(LaundryOrder.total), 0)
    ).scalar()

    total_customers = Customer.query.count()
    total_orders = LaundryOrder.query.count()

    active_orders = LaundryOrder.query.filter(
        LaundryOrder.status.notin_(["Handed Over", "Cancelled"])
    ).count()

    return render_template(
        "dashboard.html",
        todays_order_count=len(today_orders),
        revenue_today=revenue_today,
        ready_for_pickup=ready_for_pickup,
        pending_payments=pending_payments,
        total_customers=total_customers,
        total_orders=total_orders,
        active_orders=active_orders,
        revenue=total_revenue,
        workflow=workflow,
        max_workflow_count=max_workflow_count,
        recent_orders=recent_orders,
        low_stock=low_stock,
        orders_today=len(today_orders),
        today_orders=len(today_orders),
        today_revenue=revenue_today,
        ready_orders=ready_for_pickup,
        low_stock_items=low_stock,
        recent_activities=recent_activities,
    )

@app.route("/orders/ready-for-delivery")
def ready_delivery_orders():
    ready_orders = (
        LaundryOrder.query
        .filter_by(status="Ready for Delivery")
        .order_by(LaundryOrder.created_at.asc())
        .all()
    )

    return render_template(
        "ready_orders.html",
        ready_orders=ready_orders
    )
# PENDING PAYMENT ORDERS
@app.route("/orders/pending-payments")
def pending_payment_orders():

    pending_orders = LaundryOrder.query.filter_by(
        payment_status="Pending"
    ).order_by(
        LaundryOrder.created_at.asc()
    ).all()

    return render_template(
        "pending_payments.html",
        pending_orders=pending_orders
    )
# =========================================================
# 8. CUSTOMER MANAGEMENT
# =========================================================

@app.route("/customers", methods=["GET", "POST"])
def customers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not phone:
            flash(
                "Customer name and phone number are required.",
                "error",
            )
            return redirect(url_for("customers"))

        existing_phone = Customer.query.filter_by(
            phone=phone
        ).first()

        if existing_phone:
            flash(
                "This phone number is already registered.",
                "error",
            )
            return redirect(url_for("customers"))

        customer = Customer(
            name=name,
            phone=phone,
            address=address,
        )

        try:
            db.session.add(customer)
            db.session.commit()
            flash(
                "Customer registered successfully!",
                "success",
            )
        except Exception:
            db.session.rollback()
            flash(
                "Unable to register the customer. Please try again.",
                "error",
            )

        return redirect(url_for("customers"))

    query = request.args.get("q", "").strip()
    customers_query = Customer.query

    if query:
        search_pattern = f"%{query}%"
        customers_query = customers_query.filter(
            or_(
                Customer.name.ilike(search_pattern),
                Customer.phone.ilike(search_pattern),
                Customer.address.ilike(search_pattern),
                cast(Customer.id, String).ilike(search_pattern),
            )
        )

    customer_records = customers_query.order_by(
        Customer.name.asc()
    ).all()

    return render_template(
        "customers.html",
        customers=customer_records,
        query=query,
    )


# =========================================================
# 9. ALL ORDERS
# =========================================================

@app.route("/orders")
def orders():
    query = request.args.get("q", "").strip()

    orders_query = LaundryOrder.query.join(Customer)

    if query:
        search_pattern = f"%{query}%"

        orders_query = orders_query.filter(
            or_(
                cast(LaundryOrder.id, String).ilike(search_pattern),
                Customer.name.ilike(search_pattern),
                Customer.phone.ilike(search_pattern),
            )
        )

    all_orders = (
        orders_query
        .order_by(LaundryOrder.created_at.desc())
        .all()
    )

    active_orders = [
        order for order in all_orders
        if order.status not in ["Handed Over", "Cancelled"]
    ]

    return render_template(
        "orders.html",
        orders=all_orders,
        active_orders=active_orders,
        statuses=STATUSES,
    )


@app.route("/customer-lookup")
def customer_lookup():
    phone = request.args.get("phone", "").strip()

    if not phone:
        return jsonify({"found": False})

    customer = Customer.query.filter_by(phone=phone).first()

    if customer:
        return jsonify({
            "found": True,
            "id": customer.id,
            "name": customer.name,
            "phone": customer.phone,
            "address": customer.address or "",
        })

    return jsonify({"found": False})


# =========================================================
# 10. CREATE ORDER
# =========================================================



@app.route("/orders/new", methods=["GET", "POST"])
def new_order():

    if request.method == "GET":
        return render_template(
            "new_order.html",
            now_date=date.today().isoformat(),
            services=SERVICES,
            categories=CATEGORIES,
            garments=GARMENTS,
            materials=MATERIALS,
            ironing_prices=IRONING_PRICES,
            dry_cleaning_prices=DRY_CLEANING_PRICES,
            express_charge=100
        )

    print(
        "DEBUG DISCOUNT:",
        request.form.get("discount_type"),
        request.form.get("discount_value")
    )

    # -----------------------------------------------------
    # CUSTOMER LOOKUP
    # -----------------------------------------------------

    phone = request.form.get("customer_phone", "").strip()
    customer = Customer.query.filter_by(phone=phone).first()

    if customer is None:
        flash(
            "Customer not found. Please register the customer first.",
            "error",
        )
        return redirect(url_for("new_order"))

    # -----------------------------------------------------
    # BASIC ORDER DETAILS
    # -----------------------------------------------------

    service = request.form.get("service", "").strip()
    category = request.form.get("garment_category", "").strip()
    item = request.form.get("garment_item", "").strip()
    material = request.form.get("material", "").strip()

    damage_notes = request.form.get(
        "damage_notes", ""
    ).strip()

    special_instructions = request.form.get(
        "special_instructions", ""
    ).strip()

    express_service = (
        request.form.get("express_service") == "on"
    )

    # Add-on checkbox selections
    starching = request.form.get("starching") == "on"
    hanger = request.form.get("hanger") == "on"
    extra_packaging = request.form.get("extra_packaging") == "on"

    due_date_text = request.form.get("due_date", "").strip()

    # Payment is managed separately in Billing.
    payment_method = "Cash"
    payment_status = "Pending"

    if service not in SERVICES:
        flash("Please select a valid service.", "error")
        return redirect(url_for("new_order"))

    pricing_type, default_rate = get_service_price(
        service, category, item
    )

    piece_count = None
    garment_records = []
    selected_items = []

    # -----------------------------------------------------
    # PER-KG SERVICES
    # -----------------------------------------------------

    if pricing_type == "kg":

        quantity = request.form.get(
            "weight_kg", type=float
        )

        selected_items = [
            selected.strip()
            for selected in request.form.getlist("garment_items")
            if selected.strip()
        ]

        if quantity is None or quantity <= 0:
            flash(
                "Please enter a valid weight in kg.",
                "error",
            )
            return redirect(url_for("new_order"))

        if not selected_items:
            flash(
                "Please select at least one garment.",
                "error",
            )
            return redirect(url_for("new_order"))

        # Validate selected garments (Garments category only).
        valid_garments = set(GARMENTS.get("Garments", []))

        invalid_items = [
            selected
            for selected in selected_items
            if selected not in valid_garments
        ]

        if invalid_items:
            flash(
                "Please select valid garments from the Garments category.",
                "error",
            )
            return redirect(url_for("new_order"))

        # Count individual garments.
        piece_count = len(selected_items)

        category = "Garments"
        item = ", ".join(selected_items)
        material = ""

        # Billing remains strictly per kg.
        rate = default_rate
        subtotal = quantity * rate

        garment_names = (
            f"{', '.join(selected_items)} "
            f"({quantity:g} kg)"
        )

        # Prepare individual garment records for tagging.
        for selected_item in selected_items:
            garment_records.append({
                "name": selected_item,
                "rate": 0,
            })

    # -----------------------------------------------------
    # PER-PIECE SERVICES
    # -----------------------------------------------------

    else:

        quantity = request.form.get(
            "quantity", type=int
        )

        selected_items = [
            selected.strip()
            for selected in request.form.getlist("garment_items")
            if selected.strip()
        ]

        # Backward compatibility with the previous form.
        if not selected_items and item and quantity:
            selected_items = [item] * quantity

        if quantity is None or quantity <= 0:
            flash(
                "Please enter a valid number of pieces.",
                "error",
            )
            return redirect(url_for("new_order"))

        if len(selected_items) != quantity:
            flash(
                "Please select a garment for every piece.",
                "error",
            )
            return redirect(url_for("new_order"))

        # Validate all selected garments.
        all_valid_garments = {
            garment
            for garment_list in GARMENTS.values()
            for garment in garment_list
        }

        invalid_items = [
            selected
            for selected in selected_items
            if selected not in all_valid_garments
        ]

        if invalid_items:
            flash(
                "One or more selected garments are invalid.",
                "error",
            )
            return redirect(url_for("new_order"))

        if material not in MATERIALS:
            material = "Other"

        # Calculate each garment's price separately.
        garment_subtotals = []

        for selected_item in selected_items:

            _, garment_rate = get_service_price(
                service, "", selected_item
            )

            garment_subtotals.append(garment_rate)

            garment_records.append({
                "name": selected_item,
                "rate": garment_rate,
            })

        subtotal = sum(garment_subtotals)

        # Store the average rate in the existing rate column.
        rate = subtotal / quantity

        # Determine garment category.
        selected_categories = []

        for selected_item in selected_items:
            for category_name, garment_list in GARMENTS.items():
                if selected_item in garment_list:
                    selected_categories.append(category_name)
                    break

        unique_categories = set(selected_categories)

        if len(unique_categories) == 1:
            category = selected_categories[0]
        else:
            category = "Multiple"

        garment_names = ", ".join(selected_items)
        item = ", ".join(selected_items)

    # -----------------------------------------------------
    # DELIVERY DATE VALIDATION
    # -----------------------------------------------------

    due_date = None

    if due_date_text:
        try:
            due_date = datetime.strptime(
                due_date_text, "%Y-%m-%d"
            ).date()
        except ValueError:
            flash(
                "Please select a valid due date.",
                "error",
            )
            return redirect(url_for("new_order"))

    # -----------------------------------------------------
    # BILL CALCULATION WITH DISCOUNT
    # -----------------------------------------------------

    subtotal = round(subtotal, 2)

    discount_type = request.form.get(
        "discount_type", ""
    ).strip().lower()

    discount_value = request.form.get(
        "discount_value", type=float
    ) or 0

    if discount_value < 0:
        flash("Discount cannot be negative.", "error")
        return redirect(url_for("new_order"))

    discount_amount = 0

    if discount_value > 0:

        if discount_type == "percentage":

            if discount_value > 100:
                flash(
                    "Percentage discount cannot exceed 100%.",
                    "error",
                )
                return redirect(url_for("new_order"))

            discount_amount = subtotal * discount_value / 100

        elif discount_type == "fixed":

            discount_amount = min(discount_value, subtotal)

        else:
            flash(
                "Please select a valid discount type.",
                "error",
            )
            return redirect(url_for("new_order"))

    # -----------------------------------------------------
    # FINAL BILL CALCULATION
    # This must remain OUTSIDE the discount condition.
    # -----------------------------------------------------

    discount_amount = round(discount_amount, 2)

    express_charge = (
        EXPRESS_CHARGE if express_service else 0
    )

    addon_total = (
        (35 if starching else 0)
        + (20 if hanger else 0)
        + (25 if extra_packaging else 0)
    )

    total = round(
        subtotal - discount_amount + express_charge + addon_total,
        2,
    )

    # -----------------------------------------------------
    # CREATE ORDER RECORD
    # -----------------------------------------------------

    order = LaundryOrder(
        customer_id=customer.id,
        pricing_type=pricing_type,
        quantity=quantity,
        piece_count=piece_count,
        rate=rate,
        subtotal=subtotal,
        discount_type=discount_type,
        discount_value=discount_value,
        discount_amount=discount_amount,
        total=total,
        payment_method=payment_method,
        payment_status=payment_status,
        status="Received",
        garment_names=garment_names,
        damage_notes=damage_notes,
        special_instructions=special_instructions,
        due_date=due_date,
        service=service,
        garment_category=category,
        garment_item=item,
        material=material,
        express_service=express_service,
        starching=starching,
        hanger=hanger,
        extra_packaging=extra_packaging,
    )

    db.session.add(order)
    db.session.flush()

    # -----------------------------------------------------
    # CREATE INDIVIDUAL GARMENT TAGS
    # -----------------------------------------------------

    if garment_records:

        total_pieces = len(garment_records)

        for index, garment_record in enumerate(
            garment_records, start=1
        ):

            tag_code = generate_garment_tag(
                order,
                index,
                total_pieces,
            )

            db.session.add(
                Garment(
                    order_id=order.id,
                    name=garment_record["name"],
                    tag_code=tag_code,
                    damage_notes=damage_notes,
                )
            )

    # -----------------------------------------------------
    # RECORD ACTIVITY
    # -----------------------------------------------------

    if pricing_type == "kg":
        quantity_description = (
            f"{', '.join(selected_items)}, "
            f"{quantity:g} kg, {piece_count} garments"
        )
    else:
        quantity_description = ", ".join(selected_items)

    record_activity(
        "Order Created",
        (
            f"Order #{order.id} created for {customer.name}. "
            f"Service: {service}. "
            f"Garments: {quantity_description}. "
            f"Subtotal: ₹{subtotal:.2f}. "
            f"Discount: ₹{discount_amount:.2f}. "
            f"Express: {'Yes' if express_service else 'No'}. "
            f"Add-ons: ₹{addon_total:.2f}. "
            f"Total: ₹{total:.2f}."
        ),
    )

    # SAVE ORDER, GARMENTS AND ACTIVITY
    db.session.commit()

    # -----------------------------------------------------
    # SUCCESS
    # -----------------------------------------------------

    flash(
        f"Order #{order.id} created successfully.",
        "success",
    )

    return redirect(
        url_for("order_detail", order_id=order.id)
    )

# =========================================================
# 11. ORDER DETAILS
# =========================================================

@app.route("/orders/<int:order_id>")
def order_detail(order_id):
    order = db.get_or_404(LaundryOrder, order_id)

    return render_template(
        "order_detail.html",
        order=order,
        statuses=STATUSES,
    )


# =========================================================
# 12. QUICK ORDER STATUS UPDATE
# =========================================================


@app.route("/orders/<int:order_id>/quick-update", methods=["POST"])
def quick_update_order(order_id):
    order = db.get_or_404(LaundryOrder, order_id)
    db.session.refresh(order)

    new_status = request.form.get("status", "").strip()

    if new_status not in STATUSES:
        flash("Invalid order status.", "error")
        return redirect(url_for("orders"))

    old_status = order.status
    old_payment_status = order.payment_status

    # LOCK CANCELLED ORDERS
    if (old_status or "").strip().casefold() == "cancelled":
        flash(
            "This order has been cancelled. No further updates are allowed.",
            "error",
        )
        return redirect(url_for("orders"))

    # PREVENT CANCELLING PAID ORDERS
    if (
        new_status.casefold() == "cancelled"
        and (old_payment_status or "").strip().casefold() == "paid"
    ):
        flash(
            "This order cannot be cancelled because payment has already been completed.",
            "error",
        )
        return redirect(url_for("orders"))

    order.status = new_status

    if new_status == "Handed Over":
        release_order_rack_locations(order)

    record_activity(
        "Order Status Updated",
        f"Order #{order.id}: {old_status} → {new_status}.",
    )

    db.session.commit()

    flash(f"Order #{order.id} status updated.", "success")

    return redirect(url_for("orders"))


# =========================================================
# 13. FULL ORDER UPDATE
# =========================================================


@app.route("/orders/<int:order_id>/update", methods=["POST"])
def update_order(order_id):
    order = db.get_or_404(LaundryOrder, order_id)
    db.session.refresh(order)

    new_status = request.form.get(
        "status", order.status
    ).strip()

    old_status = order.status
    old_payment_status = order.payment_status

    new_payment_status = request.form.get(
        "payment_status", order.payment_status
    )

    # LOCK CANCELLED ORDERS
    if (old_status or "").strip().casefold() == "cancelled":
        flash(
            "This order has been cancelled. No further updates are allowed.",
            "error",
        )
        return redirect(
            url_for("order_detail", order_id=order.id)
        )

    # PREVENT PAID ORDERS FROM BECOMING PENDING
    if (old_payment_status or "").strip().casefold() == "paid":
        new_payment_status = "Paid"

    if new_payment_status not in ["Pending", "Paid"]:
        new_payment_status = order.payment_status

    # PREVENT CANCELLING PAID ORDERS
    if (
        new_status.casefold() == "cancelled"
        and (
            (old_payment_status or "").strip().casefold() == "paid"
            or (new_payment_status or "").strip().casefold() == "paid"
        )
    ):
        flash(
            "This order cannot be cancelled because payment has already been completed.",
            "error",
        )
        return redirect(
            url_for("order_detail", order_id=order.id)
        )

    if new_status in STATUSES:
        order.status = new_status

    order.payment_status = new_payment_status

    if order.status == "Handed Over":
        release_order_rack_locations(order)

    record_activity(
        "Order Updated",
        (
            f"Order #{order.id} details were updated. "
            f"Status: {old_status} → {order.status}. "
            f"Payment: {order.payment_status}."
        ),
    )

    db.session.commit()

    flash("Order updated successfully.", "success")

    return redirect(url_for("order_detail", order_id=order.id))

# =========================================================
# WHATSAPP ORDER STATUS NOTIFICATION
# =========================================================

@app.route("/orders/<int:order_id>/whatsapp-status")
def whatsapp_status(order_id):

    order = db.get_or_404(LaundryOrder, order_id)
    customer = order.customer

    phone = "".join(
        character for character in customer.phone
        if character.isdigit()
    )

    # Add India's country code for 10-digit numbers.
    if len(phone) == 10:
        phone = "91" + phone

    if len(phone) < 10:
        flash("Customer phone number is invalid.", "error")
        return redirect(
            url_for("order_detail", order_id=order.id)
        )

    message = (
        f"Hello {customer.name}! "
        f"Update regarding your LaundryOS order #{order.id}. "
        f"Service: {order.service}. "
        f"Current Status: {order.status}. "
    )

    if order.status != "Cancelled" and order.due_date:
        message += (
        f"Expected Delivery: "
        f"{order.due_date.strftime('%d %b %Y')}. "
        )   
    message += "Thank you for choosing LaundryOS!"

    whatsapp_url = (
        f"https://wa.me/{phone}?"
        f"{urlencode({'text': message})}"
    )

    return redirect(whatsapp_url)

# =========================================================
# 14. RECEIPT
# =========================================================


@app.route("/orders/<int:order_id>/receipt")
def receipt(order_id):
    order = db.get_or_404(LaundryOrder, order_id)

    item_rows = []

    # -----------------------------------------------------
    # PIECE-BASED BILLING
    # -----------------------------------------------------

    if order.pricing_type == "piece":

        grouped_items = {}

        for garment in order.garments:
            grouped_items[garment.name] = (
                grouped_items.get(garment.name, 0) + 1
            )

        for garment_name, quantity in grouped_items.items():

            _, unit_rate = get_service_price(
                order.service, "", garment_name
            )

            item_amount = quantity * unit_rate

            item_rows.append({
                "name": garment_name,
                "quantity": quantity,
                "unit": "piece(s)",
                "rate": unit_rate,
                "amount": item_amount,
            })

        calculated_subtotal = sum(
            item["amount"] for item in item_rows
        )

    # -----------------------------------------------------
    # WEIGHT-BASED BILLING
    # -----------------------------------------------------

    else:

        quantity = order.quantity or 0
        rate = order.rate or 0

        item_amount = quantity * rate

        item_rows.append({
            "name": order.service or "Laundry Service",
            "quantity": quantity,
            "unit": "kg",
            "rate": rate,
            "amount": item_amount,
        })

        calculated_subtotal = item_amount

    # -----------------------------------------------------
    # SERVICE SUBTOTAL
    # -----------------------------------------------------

    service_subtotal = (
        order.subtotal
        if order.subtotal and order.subtotal > 0
        else calculated_subtotal
    )

    # -----------------------------------------------------
    # EXPRESS CHARGE
    # -----------------------------------------------------

    express_charge = (
        EXPRESS_CHARGE if order.express_service else 0
    )

    # -----------------------------------------------------
    # ADD-ON SERVICE CHARGES
    # -----------------------------------------------------

    addon_rows = []

    if order.starching:
        addon_rows.append({
            "name": "Starching",
            "amount": 35,
        })

    if order.hanger:
        addon_rows.append({
            "name": "Hanger",
            "amount": 20,
        })

    if order.extra_packaging:
        addon_rows.append({
            "name": "Extra Packaging",
            "amount": 25,
        })

    addon_total = sum(
        addon["amount"] for addon in addon_rows
    )

    # -----------------------------------------------------
    # RENDER RECEIPT
    # -----------------------------------------------------

    return render_template(
        "receipt.html",
        order=order,
        item_rows=item_rows,
        service_subtotal=service_subtotal,
        express_charge=express_charge,
        addon_rows=addon_rows,
        addon_total=addon_total,
    )

# =========================================================
# 15. GARMENT QR CODE
# =========================================================

@app.route("/garment/<int:garment_id>/qr")
def garment_qr(garment_id):

    garment = db.get_or_404(Garment, garment_id)
    order = garment.order
    customer = order.customer

    qr_text = "\n".join([
        "LAUNDRYOS GARMENT DETAILS",
        f"Garment ID: {garment.tag_code}",
        f"Order ID: {order.id}",
        f"Customer Name: {customer.name}",
        f"Customer Phone: {customer.phone}",
        f"Service: {order.service}",
        f"Garment: {garment.name}",
        f"Order Status: {order.status}",
        f"Rack Location: {garment.rack_location or 'Not assigned'}"
    ])

    print("QR CONTENT:", qr_text, flush=True)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4
    )

    qr.add_data(qr_text)
    qr.make(fit=True)

    qr_image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    image_buffer = BytesIO()
    qr_image.save(image_buffer, format="PNG")
    image_buffer.seek(0)

    return send_file(
        image_buffer,
        mimetype="image/png",
        download_name=f"{garment.tag_code}.png"
    )


# =========================================================
# 15A. PRINT GARMENT TAG
# =========================================================

@app.route("/garment/<int:garment_id>/tag")
def print_garment_tag(garment_id):
    garment = db.get_or_404(Garment, garment_id)

    return render_template(
        "tag_print.html",
        garment=garment,
    )


# =========================================================
# 16. INVENTORY
# =========================================================

@app.route("/inventory", methods=["GET", "POST"])
def inventory():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        quantity = request.form.get("quantity", type=float)
        unit = request.form.get("unit", "units").strip()
        minimum_stock = request.form.get(
            "minimum_stock", type=float
        )

        if not name or quantity is None or quantity < 0:
            flash(
                "Enter a valid inventory item and quantity.",
                "error",
            )
            return redirect(url_for("inventory"))

        if minimum_stock is None or minimum_stock < 0:
            minimum_stock = 5

        item = InventoryItem(
            name=name,
            quantity=quantity,
            unit=unit or "units",
            minimum_stock=minimum_stock,
        )

        db.session.add(item)
        db.session.flush()

        record_activity(
            "Inventory Item Added",
            f"Added {name} to inventory.",
        )

        db.session.commit()
        flash("Inventory item added successfully.", "success")

        return redirect(url_for("inventory"))

    inventory_items = InventoryItem.query.order_by(
        InventoryItem.name.asc()
    ).all()

    return render_template(
        "inventory.html",
        inventory_items=inventory_items,
        items=inventory_items,
    )


@app.route("/inventory/<int:item_id>/adjust", methods=["POST"])
def adjust_inventory(item_id):
    item = db.get_or_404(InventoryItem, item_id)
    adjustment = request.form.get("adjustment", type=float)

    if adjustment is None:
        flash("Enter a valid adjustment quantity.", "error")
        return redirect(url_for("inventory"))

    new_quantity = item.quantity + adjustment

    if new_quantity < 0:
        flash("Inventory quantity cannot be negative.", "error")
        return redirect(url_for("inventory"))

    item.quantity = new_quantity

    record_activity(
        "Inventory Adjusted",
        f"{item.name} quantity changed by {adjustment}.",
    )

    db.session.commit()
    flash("Inventory updated successfully.", "success")

    return redirect(url_for("inventory"))


# =========================================================
# 17. GARMENT TRACKING
# =========================================================

@app.route("/tracking")
def tracking():
    query = request.args.get("q", "").strip()

    garments_query = Garment.query.join(
        LaundryOrder
    ).join(Customer)

    if query:
        pattern = f"%{query}%"

        garments_query = garments_query.filter(
            or_(
                Garment.tag_code.ilike(pattern),
                Garment.name.ilike(pattern),
                Customer.name.ilike(pattern),
                Customer.phone.ilike(pattern),
                cast(LaundryOrder.id, String).ilike(pattern),
            )
        )

    garments = (
        garments_query
        .order_by(Garment.id.desc())
        .all()
    )

    return render_template(
        "tracking.html",
        garments=garments,
        query=query,
    )


# =========================================================
# 18. BILLING AND PAYMENT REGISTER
# =========================================================


@app.route("/billing")
def billing():
    all_orders = (
        LaundryOrder.query
        .order_by(LaundryOrder.created_at.desc())
        .all()
    )

    paid_total = sum(
        order.total
        for order in all_orders
        if order.payment_status == "Paid"
    )

    pending_total = sum(
        order.total
        for order in all_orders
        if order.payment_status != "Paid"
    )

    payment_filter = request.args.get("filter", "all")

    if payment_filter == "pending":
        display_orders = [
            order for order in all_orders
            if order.payment_status != "Paid"
        ]
    else:
        display_orders = all_orders

    return render_template(
        "billing.html",
        orders=display_orders,
        paid_total=paid_total,
        pending_total=pending_total,
        upi_id=UPI_ID,
        upi_business_name=UPI_BUSINESS_NAME,
        payment_filter=payment_filter,
    )

# =========================================================
# 19. EXACT-AMOUNT UPI QR CODE
# =========================================================

@app.route("/orders/<int:order_id>/upi-qr")
def upi_qr(order_id):
    order = db.get_or_404(LaundryOrder, order_id)

    if order.payment_method != "UPI":
        return "UPI QR is available only for UPI orders.", 400

    if order.payment_status == "Paid":
        return "This order is already marked as Paid.", 400

    if order.total is None or order.total <= 0:
        return "Invalid payment amount.", 400

    amount = f"{order.total:.2f}"

    upi_parameters = {
        "pa": UPI_ID,
        "pn": UPI_BUSINESS_NAME,
        "am": amount,
        "cu": "INR",
        "tn": f"LaundryOS Order {order.id}",
    }

    upi_uri = "upi://pay?" + urlencode(upi_parameters)

    qr_image = qrcode.make(upi_uri)

    image_buffer = BytesIO()
    qr_image.save(image_buffer, format="PNG")
    image_buffer.seek(0)

    return send_file(
        image_buffer,
        mimetype="image/png",
        download_name=f"LaundryOS_Order_{order.id}_UPI.png",
    )


# =========================================================
# 20. UPDATE PAYMENT STATUS
# =========================================================


@app.route("/orders/<int:order_id>/payment", methods=["POST"])
def update_payment(order_id):
    order = db.get_or_404(LaundryOrder, order_id)
    db.session.refresh(order)

    payment_status = request.form.get(
        "payment_status", "Pending"
    )

    payment_method = request.form.get(
        "payment_method", order.payment_method
    )

    old_payment_status = order.payment_status

    # LOCK CANCELLED ORDERS
    if (order.status or "").strip().casefold() == "cancelled":
        flash(
            "Payment cannot be accepted for a cancelled order.",
            "error",
        )
        return redirect(
            request.referrer or url_for("billing")
        )

    if payment_status not in ["Pending", "Paid"]:
        payment_status = order.payment_status

    # PREVENT REVERSING COMPLETED PAYMENT
    if (old_payment_status or "").strip().casefold() == "paid":
        flash(
            "This order is already paid. Its payment status cannot be reversed.",
            "error",
        )
        return redirect(
            request.referrer or url_for("billing")
        )

    if payment_method not in ["UPI", "Card", "Cash", "Other"]:
        payment_method = order.payment_method

    order.payment_status = payment_status
    order.payment_method = payment_method

    record_activity(
        "Payment Updated",
        (
            f"Order #{order.id} payment marked "
            f"{payment_status} via {payment_method}."
        ),
    )

    db.session.commit()

    flash("Payment record updated.", "success")

    return redirect(
        request.referrer or url_for("billing")
    )
# =========================================================
# 21. RACK AND SHELF LOCATIONS
# =========================================================

@app.route("/racks", methods=["GET", "POST"])
def racks():
    excluded_statuses = ["Handed Over", "Cancelled"]

    # SAVE RACK LOCATION
    if request.method == "POST":
        garment_id = request.form.get("garment_id", type=int)
        rack_location = request.form.get(
            "rack_location", ""
        ).strip()

        if not garment_id:
            flash("Please select a garment.", "error")
            return redirect(url_for("racks"))

        garment = db.session.get(Garment, garment_id)

        if garment is None:
            flash(
                "Garment not found. Please refresh the page.",
                "error",
            )
            return redirect(url_for("racks"))

        if (
            not garment.order
            or garment.order.status in excluded_statuses
        ):
            flash(
                "Completed or cancelled orders cannot be assigned a rack.",
                "error",
            )
            return redirect(url_for("racks"))

        valid_locations = {
            f"R-{rack_number:02d}-{shelf}"
            for rack_number in range(1, 9)
            for shelf in ["A", "B", "C"]
        }

        if rack_location not in valid_locations:
            flash(
                "Please select a valid rack and shelf.",
                "error",
            )
            return redirect(url_for("racks"))

        existing_garment = (
            Garment.query
            .join(LaundryOrder)
            .filter(
                Garment.rack_location == rack_location,
                Garment.id != garment.id,
                LaundryOrder.status.notin_(excluded_statuses),
            )
            .first()
        )

        if existing_garment:
            flash(
                f"{rack_location} is already occupied by "
                f"tag {existing_garment.tag_code}.",
                "error",
            )
            return redirect(url_for("racks"))

        old_location = garment.rack_location or "Unassigned"
        garment.rack_location = rack_location

        record_activity(
            "Rack Location Updated",
            f"Tag {garment.tag_code}: {old_location} → {rack_location}.",
        )

        db.session.commit()
        flash("Rack location saved successfully.", "success")

        return redirect(url_for("racks"))

    # GET ACTIVE ORDERS
    active_orders = (
        LaundryOrder.query
        .filter(LaundryOrder.status.notin_(excluded_statuses))
        .order_by(LaundryOrder.id.desc())
        .all()
    )

    # CREATE MISSING GARMENT TAGS
    
    created_missing_tags = False

    for order in active_orders:

        if not order.garments:

            if order.pricing_type == "kg":

                garment_name = (
                    order.garment_names
                    or f"{order.service or 'Laundry'} batch"
                )

                total_pieces = 1

            else:

                garment_name = (
                    order.garment_item
                    or order.garment_names
                    or "Laundry item"
                )

                total_pieces = 1

            tag_code = generate_garment_tag(
                order,
                1,
                total_pieces,
            )

            db.session.add(
                Garment(
                    order_id=order.id,
                    name=garment_name,
                    tag_code=tag_code,
                    damage_notes=order.damage_notes or "",
                    rack_location="",
                )
            )

            created_missing_tags = True

    if created_missing_tags:
        db.session.commit()


    # FETCH GARMENTS FOR THE RACK PAGE
    garments = (
        Garment.query
        .join(LaundryOrder)
        .filter(LaundryOrder.status.notin_(excluded_statuses))
        .order_by(Garment.id.desc())
        .all()
    )

    available_garments = sorted(
        garments,
        key=lambda garment: (
            bool((garment.rack_location or "").strip()),
            -garment.id,
        ),
    )

    rack_names = [
        f"R-{number:02d}"
        for number in range(1, 9)
    ]

    occupied_locations = {
        garment.rack_location
        for garment in garments
        if (garment.rack_location or "").strip()
    }

    ready_count = sum(
        1
        for garment in garments
        if garment.order
        and garment.order.status == "Ready for Delivery"
    )

    assigned_count = len(occupied_locations)

    return render_template(
        "racks.html",
        garments=garments,
        available_garments=available_garments,
        rack_names=rack_names,
        occupied_locations=occupied_locations,
        ready_count=ready_count,
        assigned_count=assigned_count,
    )


# =========================================================
# 22. REPORTS AND ANALYTICS
# =========================================================


@app.route("/reports")
def reports():
    all_orders = (
        LaundryOrder.query
        .order_by(LaundryOrder.created_at.desc())
        .all()
    )

    paid_orders = [
        order for order in all_orders
        if order.payment_status == "Paid"
    ]

    service_totals = {}
    service_order_counts = {}
    payment_totals = {}
    status_totals = {}
    customer_stats = {}

    for order in all_orders:
        service_name = order.service or "Other"
        payment_method = order.payment_method or "Other"
        status_name = order.status or "Other"

        # Service-wise revenue
        service_totals[service_name] = (
            service_totals.get(service_name, 0) + order.total
        )

        # Service-wise order count
        service_order_counts[service_name] = (
            service_order_counts.get(service_name, 0) + 1
        )

        # Payment summary
        if order.payment_status == "Paid":
            payment_totals[payment_method] = (
                payment_totals.get(payment_method, 0) + order.total
            )

        # Order status summary
        status_totals[status_name] = (
            status_totals.get(status_name, 0) + 1
        )

        # Customer-wise order count
        if order.customer:
            customer_id = order.customer.id

            if customer_id not in customer_stats:
                customer_stats[customer_id] = {
                    "name": order.customer.name,
                    "phone": order.customer.phone,
                    "orders": 0,
                    "total_spent": 0
                }

            customer_stats[customer_id]["orders"] += 1
            customer_stats[customer_id]["total_spent"] += order.total

    # Top 5 customers by number of orders
    top_customers = sorted(
        customer_stats.values(),
        key=lambda customer: customer["orders"],
        reverse=True
    )[:5]

    # Services ranked by number of orders
    top_services = sorted(
        service_order_counts.items(),
        key=lambda service: service[1],
        reverse=True
    )[:5]

    max_service_orders = max(
        [count for service, count in top_services] + [1]
    )

    paid_revenue = sum(order.total for order in paid_orders)
    total_value = sum(order.total for order in all_orders)

    pending_value = sum(
        order.total for order in all_orders
        if order.payment_status != "Paid"
    )

    return render_template(
        "reports.html",
        orders=all_orders,
        paid_revenue=paid_revenue,
        total_value=total_value,
        pending_value=pending_value,
        service_totals=service_totals,
        payment_totals=payment_totals,
        status_totals=status_totals,
        top_customers=top_customers,
        top_services=top_services,
        max_service_orders=max_service_orders
    )



# =========================================================
# 23. RUN APPLICATION
# =========================================================
print("REGISTERED ROUTES:")
print(app.url_map)
if __name__ == "__main__":
    app.run(debug=True)
