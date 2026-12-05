# LaundryOS
LaundryOS is a web-based laundry management and billing system designed to digitize the daily operations of a laundry business.
# LaundryOS – Laundry Management, Billing and Garment Tagging System

**LaundryOS** is a web-based laundry management system designed to simplify and streamline laundry operations through customer management, order processing, automated billing, garment tracking, rack organisation and payment management. It helps laundry businesses reduce manual effort, improve operational accuracy and maintain organised records throughout the garment care process.

## Features

- **Customer Management:** Maintains customer details, including name, phone number and address, and supports customer lookup for faster order creation.
- **Order Management:** Allows staff to create, update and manage laundry orders while tracking their progress through different processing stages.
- **Automated Billing:** Calculates service charges based on weight for laundry services and per-piece pricing for ironing and dry cleaning.
- **Garment Tagging:** Generates unique garment identification codes and QR codes to help identify and track individual garments within an order.
- **Rack and Shelf Management:** Helps staff organise garments by assigning storage locations and monitoring rack occupancy.
- **Order Status Tracking:** Tracks orders through stages such as Received, Sorting, Washing, Ironing, Quality Check, Ready for Delivery and Handed Over.
- **Payment Management:** Supports Cash, UPI, Card, Pending and Paid payment statuses, along with payment tracking and UPI QR generation.
- **Inventory Management:** Maintains inventory records and highlights items requiring replenishment.
- **Dashboard and Reports:** Displays operational summaries such as today's orders, revenue, ready-for-pickup orders and pending payments.
- **Express Service:** Supports express laundry processing with an additional service charge.
- **Damage Notes:** Allows staff to record garment damage or special handling requirements.
- **Activity Tracking:** Maintains activity records for important operational actions.
- **Order History:** Provides access to customer orders and their associated details.

## How It Works

1. **Customer Registration:** Staff enter customer details or search for an existing customer using their phone number.
2. **Order Creation:** Staff create a laundry order by selecting the required service, garment category and garment details.
3. **Service and Pricing Selection:** The system applies the appropriate pricing model, either per kilogram or per garment.
4. **Billing Calculation:** The system calculates the subtotal, applicable express charges and other configured billing adjustments.
5. **Garment Identification:** Garments are assigned unique tag identifiers and QR codes to support identification and tracking.
6. **Order Processing:** Staff update the order status as garments move through the laundry workflow.
7. **Rack Assignment:** Garments can be assigned to rack or shelf locations for organised storage.
8. **Payment Management:** Staff record payment details and update the payment status.
9. **Quality Check and Pickup:** Once processing is complete, garments are marked Ready for Delivery and subsequently Handed Over.
10. **Record Management:** The application maintains customer, order, garment, inventory and activity records for future reference.

## System Architecture

LaundryOS follows a web application architecture in which the user interface communicates with the Flask backend, which handles application logic and database operations.

| **Layer / Module** | **Responsibility** |
|---|---|
| Presentation Layer | Provides the web interface using HTML, CSS and JavaScript. |
| Flask Application | Handles routing, requests, validations and application workflows. |
| Customer Management Module | Stores and retrieves customer information. |
| Order Management Module | Creates orders, manages garment details and updates order statuses. |
| Billing Module | Calculates service charges, express fees and payment-related totals. |
| Garment Tagging Module | Generates unique garment tag identifiers and QR codes. |
| Rack Management Module | Organises garment storage locations and rack assignments. |
| Inventory Module | Maintains inventory records and low-stock information. |
| Activity Module | Records important operational activities. |
| Database Layer | Uses SQLite and SQLAlchemy to store and manage application data. |

## Technology Stack

- **Programming Language:** Python
- **Backend Framework:** Flask
- **Frontend:** HTML, CSS, JavaScript
- **Database:** SQLite
- **ORM:** Flask-SQLAlchemy / SQLAlchemy
- **QR Code Generation:** Python qrcode library
- **Application Environment:** Python virtual environment
- **Development IDE:** Visual Studio Code

## Project Structure

```text
LaundryOS/
│
├── app.py
├── laundry.db
├── sms_service.py
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── orders.html
│   ├── order_detail.html
│   ├── new_order.html
│   ├── customers.html
│   ├── inventory.html
│   └── racks.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   ├── images/
│   └── js/
│
├── requirements.txt
├── .env
└── README.md
```

*The structure above is an illustrative documentation layout; adjust filenames and folders to match the final repository. In particular, keep credentials in `.env` and exclude them from version control.*

## Installation and Setup

Follow these steps to run LaundryOS locally.

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/laundryos.git
cd laundryos
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Virtual Environment

For Windows PowerShell:

```powershell
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root if environment-based configuration is used:

```env
SECRET_KEY=your_secret_key
```

Add any other required configuration values used by your implementation. Do not commit secrets to GitHub.

### 6. Run the Application

```bash
python app.py
```

The application will usually be available at:

`http://127.0.0.1:5000`

## Database

LaundryOS uses SQLite to store application data locally.

The database maintains records related to:

- Customers
- Laundry orders
- Individual garments and tag identifiers
- Inventory items
- Activity logs

SQLAlchemy provides ORM-based database interaction, while application startup creates database tables and applies supported schema adjustments.

## Security and Data Management

- Application configuration and sensitive credentials should be maintained outside publicly accessible files.
- Environment files should be excluded from version control.
- Database operations are handled through SQLAlchemy.
- Order and payment status validations help prevent invalid state transitions.
- Database backups should be maintained to protect customer and order records.

## Project Objective

LaundryOS aims to modernise traditional laundry operations by bringing customer management, billing, garment identification, order tracking and storage organisation into a single digital platform. The system is designed to improve accuracy, reduce manual work and provide better visibility into daily laundry operations.

## Individual Contribution

The project was independently developed as a practical application of web development and database management concepts.

My contribution includes:

- Identifying operational requirements and designing the application workflow.
- Developing the Flask backend and integrating it with SQLite using SQLAlchemy.
- Implementing customer and order management functionality.
- Developing billing logic for weight-based and piece-based laundry services.
- Implementing garment identification and QR code generation.
- Building rack management, inventory and payment tracking features.
- Designing and refining the web interface.
- Testing application workflows, handling errors and improving data consistency.

## Major Technical Challenges

- **Multiple Pricing Models:** Implementing accurate billing for both weight-based and per-piece services.
- **Garment Identification:** Designing unique tag codes that associate garments with their orders and support individual tracking.
- **Database Relationships:** Maintaining consistent relationships between customers, orders and garments.
- **Rack Organisation:** Managing garment storage assignments and releasing locations when orders are completed or handed over.
- **Payment and Status Validation:** Preventing invalid changes, such as reverting paid orders to pending or cancelling paid orders.
- **Database Schema Evolution:** Updating the database structure while preserving existing records.
- **Backend and Frontend Integration:** Ensuring forms, routes, templates and database operations work together reliably.

## Current Project Status

LaundryOS is being developed as a functional local web application prototype. Core workflows involving customer management, order creation, billing, garment tagging, payment tracking and rack organisation have been implemented and are undergoing integration, testing and refinement.

Further improvements can include enhanced reporting, streamlined customer communication, deployment and additional workflow automation.

---

**LaundryOS – Organise. Track. Clean. Deliver.**
