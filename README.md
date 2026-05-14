# Pet Shop Order and Product Inventory Management System

This is a Python Tkinter desktop application for managing pet shop products,
customer orders, inventory reports, and order email receipts.

## Business Scenario

The selected business is a pet shop that sells dog food, treats, grooming
items, hygiene supplies, and accessories. This is a practical example because
pet owners often make repeat purchases, buy multiple items per visit, and need
receipts for larger food and supply orders. The system replaces the manual
process with a local POS workflow:

1. The cashier logs in.
2. The cashier maintains the product inventory.
3. A customer orders one or more products.
4. The system saves the order in SQLite.
5. Product stock decreases and quantity sold increases.
6. The customer receives an email receipt through SMTP.
7. The owner checks products and orders through reports.

## Demo Login

- Username: `admin`
- Password: `admin123`

## How to Run

From this folder:

```powershell
python -m pip install -r requirements.txt
```

```powershell
python main.py
```

If you only need to run the app without PDF export, the GUI can still open
without ReportLab. PDF export requires this dependency:

```powershell
python -m pip install -r requirements.txt
```

If the system Python launcher fails on this machine, use the bundled runtime:

```powershell
& "C:\Users\Christian Dave Vilan\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" main.py
```

## SMTP Email Setup

The app sends real order receipts through SMTP. Put these values in a local
`.env` file in the project folder:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-new-gmail-app-password
EMAIL_FROM=your-email@gmail.com
EMAIL_FROM_NAME=HappyPaws
```

The repository includes `.env.example` as a safe template. The real `.env` file
is ignored by `.gitignore` because it contains private credentials.

`SMTP_USERNAME` may also be used instead of `SMTP_USER`, and
`SMTP_FROM_EMAIL` may also be used instead of `EMAIL_FROM`.

If SMTP settings are missing or invalid, the order is still saved and the email
status is recorded as `failed` in the Orders Report. This means the system
never loses order data due to email configuration issues — the email log simply
reflects the delivery outcome.

## Technologies Used

- Python
- Tkinter / ttk (desktop UI, dialogs, tables, and canvas charts)
- SQLite
- ReportLab PDF reports
- JSON file handling
- CSV file handling
- SMTP email
- `unittest`

## Dictionary Usage

The system uses Python dictionaries as a core data structure throughout the
application:

- **Cart storage**: `cart_quantities_by_product_id` maps `product_id` to order
  quantity during checkout (`app.py`, `services/order_service.py`).
- **Product lookup**: `product_choice_ids_by_label` maps display labels to
  product IDs for the order combobox (`app.py`).
- **Report rows**: each report row is a dictionary of field names to values,
  used for CSV/PDF export and Treeview display (`services/report_service.py`).
- **JSON inventory backup**: products are serialized as dictionaries when
  writing `inventory_backup.json` (`services/file_service.py`).
- **Sample data seeding**: product lookup by name uses a dictionary for
  idempotent seeding (`sample_data.py`).
- **Dashboard metrics**: metrics are returned as a dictionary from the service
  layer to the GUI (`services/dashboard_service.py`).

SQLite is used for durable, relational storage (orders, customers, products),
while dictionaries handle in-memory data flow, cart state, and file
serialization.

## Generated Files

- `inventory.db` stores products, orders, order items, and email logs.
- `inventory_backup.json` stores a file backup of active products.
- `products_report.csv` is created when exporting the products report.
- `orders_report.csv` is created when exporting the orders report.
- `products_report.pdf` is created when exporting the products PDF report.
- `orders_report.pdf` is created when exporting the orders PDF report.

## Code Structure

- `interfaces/` defines replaceable contracts for email, file handling, and
  repositories.
- `repositories/` contains SQLite data access classes, grouped by table or table
  relationship.
- `services/` contains business rules and infrastructure service
  implementations.
- `app.py` is responsible for the Tkinter interface and dependency wiring.
- `models.py` contains the business data objects.

## Database Schema / ERD

The system uses SQLite with five related tables. Products are stored separately
from orders so inventory can be updated when products are sold. Customers are
stored separately from orders so repeat customers can be tracked by email.

```text
customers (1) -------- (many) orders (1) -------- (many) order_items
                                              |
                                              | (many)
                                              v
                                           email_logs

products (1) -------- (many) order_items
```

| Table | Primary Key | Foreign Keys | Important Fields | Purpose |
|---|---|---|---|---|
| `products` | `product_id` | None | `name`, `price`, `quantity_on_hand`, `quantity_sold`, `is_active` | Stores inventory items and tracks stock/sales quantity. |
| `customers` | `customer_id` | None | `name`, `email` | Stores customer identity and email for order receipts. |
| `orders` | `order_id` | `customer_id -> customers.customer_id` | `customer_name`, `customer_email`, `ordered_at`, `total_amount` | Stores each completed customer order. |
| `order_items` | `order_item_id` | `order_id -> orders.order_id`, `product_id -> products.product_id` | `product_name`, `quantity`, `unit_price`, `line_total` | Stores the products included in each order. |
| `email_logs` | `email_log_id` | `order_id -> orders.order_id` | `customer_email`, `status`, `message`, `sent_at` | Records whether the order receipt email was sent or failed. |

Main relationships:

- One customer can have many orders.
- One order can have many order items.
- One product can appear in many order items.
- One order can have many email log attempts.

## Tests

Run the service tests from this folder:

```powershell
python -m unittest test_services.py
```

## Sample Test Data

The Dashboard loads its metrics, top sellers bar chart, and stock alerts from the SQLite
database after login. The repository also includes realistic pet shop sample
products and orders that can be seeded by tests or helper code when a fresh
database needs demonstration data:

### Products (20 items)

- Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg
- Pedigree Adult Chicken and Vegetables Dry Dog Food 3kg
- Pedigree Puppy Chicken and Egg with Milk Dry Dog Food 2.7kg
- Pedigree Adult Beef Wet Dog Food 400g (3 cans)
- Pedigree Adult Chicken Chunks in Gravy Wet Dog Food 130g (12 pouches)
- Pedigree Dentastix Large Dog Treats 112g
- Pedigree Tasty Bites Chewy Bones Beef Dog Treats 50g
- Whiskas Adult Tuna Dry Cat Food 1.2kg
- Whiskas Junior Ocean Fish with Milk Dry Cat Food 1.1kg
- Whiskas Adult Ocean Fish Wet Cat Food 400g (3 cans)
- Whiskas Adult Chicken Wet Cat Food 80g (14 pouches)
- Fancy Feast Classic Liver and Chicken Wet Cat Food 85g (12 cans)
- Aozi Adult Gold Dry Dog Food 2.5kg
- Aozi Puppy Silver Dry Dog Food 2.5kg
- Aozi Chicken Wet Dog Food 430g (2 cans)
- Doggie's Choice Tick and Flea Dog Shampoo 1L
- Earth Rated Plant-Based Dog Grooming Unscented Pet Wipes 100s
- Earth Rated Poop Bag Dispenser with Unscented Poop Bags
- Doggo Rope Ball Dog Toy Small
- M-Pets Flash Retractable 3m Dog Leash White Orange

### Pre-seeded Orders (5 customers)

| Customer | Email | Items Ordered |
|----------|-------|---------------|
| Maria Santos | maria.santos@email.com | Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg x2, Pedigree Dentastix Large Dog Treats 112g x3, Earth Rated Poop Bag Dispenser with Unscented Poop Bags x1 |
| Juan Dela Cruz | juan.delacruz@email.com | Pedigree Puppy Chicken and Egg with Milk Dry Dog Food 2.7kg x1, Doggie's Choice Tick and Flea Dog Shampoo 1L x2, Pedigree Tasty Bites Chewy Bones Beef Dog Treats 50g x3 |
| Angela Reyes | angela.reyes@email.com | Whiskas Adult Tuna Dry Cat Food 1.2kg x1, Whiskas Adult Ocean Fish Wet Cat Food 400g (3 cans) x2, Fancy Feast Classic Liver and Chicken Wet Cat Food 85g (12 cans) x1 |
| Carlos Garcia | carlos.garcia@email.com | Aozi Adult Gold Dry Dog Food 2.5kg x1, Aozi Chicken Wet Dog Food 430g (2 cans) x3, M-Pets Flash Retractable 3m Dog Leash White Orange x1 |
| Sofia Mendoza | sofia.mendoza@email.com | Pedigree Adult Chicken and Vegetables Dry Dog Food 3kg x1, Pedigree Adult Chicken Chunks in Gravy Wet Dog Food 130g (12 pouches) x2, Doggo Rope Ball Dog Toy Small x2, Earth Rated Plant-Based Dog Grooming Unscented Pet Wipes 100s x1 |

The sample product seeder is idempotent and will not duplicate existing
products. Sample orders are skipped when stock is already insufficient from a
previous seed run.

## Sample Problems for Demonstration

### Problem 1: Product Inventory

The owner wants to add `Salmon Dog Kibble 2kg` with a price of `740.00` and
quantity on hand of `18`.

Expected result:

- The product appears in the Products tab.
- `inventory_backup.json` is updated.
- The Products Report shows quantity on hand and quantity sold.

### Problem 2: Customer Order

Customer `Maria Santos` with email `maria.santos@email.com` buys:

- 2 Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg
- 3 Pedigree Dentastix Large Dog Treats 112g

Expected result:

- The order is saved in the Orders Report.
- Quantity on hand decreases.
- Quantity sold increases.
- Email status is recorded as `sent` or `failed`.

### Problem 3: Low Stock Alert

If a product has quantity on hand of `5` or below, it appears in the Dashboard
Stock Alerts table.

Expected result:

- The owner can quickly see which pet products need restocking.

## Demo Flow

Use this flow when presenting the project. It shows the main requirements in a
clear order and helps answer rubric questions without jumping around the app.

1. Run `python main.py`.
2. Login using `admin / admin123`.
3. Open the Dashboard and show the database-backed metrics, Top Sellers bar chart,
   and Stock Alerts table.
5. Open the Products tab and add a new product:
   - Name: `Salmon Dog Kibble 2kg`
   - Price: `740.00`
   - Quantity on Hand: `18`
6. Update the same product quantity to `22`, then show that the product list
   refreshes.
7. Open the Orders tab and enter a customer:
   - Name: `Maria Santos`
   - Email: `maria.santos@email.com`
8. Add at least two products to the cart and click `Checkout`.
9. Open the Products Report and show that quantity on hand decreased and
   quantity sold increased.
10. Open the Orders Report and show customer name, customer email, order date,
    email status, and total amount.
11. Export both CSV reports.
12. Export both PDF reports.
13. Explain that if SMTP credentials are configured, the email status becomes
    `sent`; otherwise, the order is still saved and the email log records
    `failed`.

## Rubric Coverage

- Database Design: products, customers, orders, order items, and email logs use
  primary keys, foreign keys, and specific data types.
- Data Entry Test Data: the dashboard includes realistic pet shop sample
  products.
- Form Validations: required fields, email format, numeric price, numeric
  quantity, positive order quantity, and stock availability are validated.
- UI: the app includes login/logout with fade transitions, dashboard metrics,
  top sellers bar chart, toast notifications, product search filtering, color-coded
  action buttons, status bar, and animated view transitions between login and
  main interface.
- Tech Stack: Python, Tkinter/ttk/Canvas, SQLite, ReportLab, JSON, CSV, SMTP,
  and unittest are used.
- OOP Concepts: the app uses classes, dataclasses, inheritance, abstract
  interfaces, object methods, repositories, and focused services.
- Reports: products and orders reports are shown in the app and exportable to
  CSV and PDF.
- Documentation: this README includes setup, business scenario, test data, and
  sample problems.
