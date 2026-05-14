from models import Customer


# 20 real pet shop products with Philippine peso pricing from Philippine retailers.
SAMPLE_STORE_PRODUCTS = [
    # Dog food and treats
    ("Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg", 299.00, 24),
    ("Pedigree Adult Chicken and Vegetables Dry Dog Food 3kg", 546.00, 18),
    ("Pedigree Puppy Chicken and Egg with Milk Dry Dog Food 2.7kg", 579.00, 16),
    ("Pedigree Adult Beef Wet Dog Food 400g (3 cans)", 348.00, 36),
    ("Pedigree Adult Chicken Chunks in Gravy Wet Dog Food 130g (12 pouches)", 429.00, 28),
    ("Pedigree Dentastix Large Dog Treats 112g", 200.00, 30),
    ("Pedigree Tasty Bites Chewy Bones Beef Dog Treats 50g", 104.00, 42),
    # Cat food
    ("Whiskas Adult Tuna Dry Cat Food 1.2kg", 294.00, 22),
    ("Whiskas Junior Ocean Fish with Milk Dry Cat Food 1.1kg", 337.00, 18),
    ("Whiskas Adult Ocean Fish Wet Cat Food 400g (3 cans)", 345.00, 30),
    ("Whiskas Adult Chicken Wet Cat Food 80g (14 pouches)", 392.00, 26),
    ("Fancy Feast Classic Liver and Chicken Wet Cat Food 85g (12 cans)", 744.00, 14),
    # Organic and premium food
    ("Aozi Adult Gold Dry Dog Food 2.5kg", 879.00, 14),
    ("Aozi Puppy Silver Dry Dog Food 2.5kg", 929.00, 12),
    ("Aozi Chicken Wet Dog Food 430g (2 cans)", 230.00, 32),
    # Grooming, hygiene, and accessories
    ("Doggie's Choice Tick and Flea Dog Shampoo 1L", 485.00, 20),
    ("Earth Rated Plant-Based Dog Grooming Unscented Pet Wipes 100s", 649.00, 16),
    ("Earth Rated Poop Bag Dispenser with Unscented Poop Bags", 399.00, 24),
    ("Doggo Rope Ball Dog Toy Small", 129.00, 35),
    ("M-Pets Flash Retractable 3m Dog Leash White Orange", 899.00, 10),
]

LEGACY_SAMPLE_PRODUCT_NAMES = [
    "Adult Dog Dry Food 5kg",
    "Puppy Dry Food 3kg",
    "Beef Wet Dog Food Can",
    "Chicken Wet Dog Food Can",
    "Grain-Free Dog Food 2kg",
    "Dental Chew Sticks Pack",
    "Training Treats Chicken",
    "Dog Multivitamin Drops",
    "Calcium Milk Bones Pack",
    "Peanut Butter Dog Biscuits",
    "Tick and Flea Shampoo",
    "Puppy Gentle Shampoo",
    "Pet Wipes 80 Sheets",
    "Dog Toothbrush Set",
    "Adjustable Dog Collar",
    "Nylon Dog Leash",
    "Stainless Steel Food Bowl",
    "Slow Feeder Bowl",
    "Squeaky Chew Toy",
    "Pet Waste Bag Rolls",
]

LEGACY_PRODUCT_REPLACEMENTS = dict(
    zip(LEGACY_SAMPLE_PRODUCT_NAMES, SAMPLE_STORE_PRODUCTS)
)

# Pre-seeded sample orders with realistic Filipino customer names
SAMPLE_ORDERS = [
    {
        "customer": ("Maria Santos", "maria.santos@email.com"),
        "items": [
            ("Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg", 2),
            ("Pedigree Dentastix Large Dog Treats 112g", 3),
            ("Earth Rated Poop Bag Dispenser with Unscented Poop Bags", 1),
        ],
    },
    {
        "customer": ("Juan Dela Cruz", "juan.delacruz@email.com"),
        "items": [
            ("Pedigree Puppy Chicken and Egg with Milk Dry Dog Food 2.7kg", 1),
            ("Doggie's Choice Tick and Flea Dog Shampoo 1L", 2),
            ("Pedigree Tasty Bites Chewy Bones Beef Dog Treats 50g", 3),
        ],
    },
    {
        "customer": ("Angela Reyes", "angela.reyes@email.com"),
        "items": [
            ("Whiskas Adult Tuna Dry Cat Food 1.2kg", 1),
            ("Whiskas Adult Ocean Fish Wet Cat Food 400g (3 cans)", 2),
            ("Fancy Feast Classic Liver and Chicken Wet Cat Food 85g (12 cans)", 1),
        ],
    },
    {
        "customer": ("Carlos Garcia", "carlos.garcia@email.com"),
        "items": [
            ("Aozi Adult Gold Dry Dog Food 2.5kg", 1),
            ("Aozi Chicken Wet Dog Food 430g (2 cans)", 3),
            ("M-Pets Flash Retractable 3m Dog Leash White Orange", 1),
        ],
    },
    {
        "customer": ("Sofia Mendoza", "sofia.mendoza@email.com"),
        "items": [
            ("Pedigree Adult Chicken and Vegetables Dry Dog Food 3kg", 1),
            ("Pedigree Adult Chicken Chunks in Gravy Wet Dog Food 130g (12 pouches)", 2),
            ("Doggo Rope Ball Dog Toy Small", 2),
            ("Earth Rated Plant-Based Dog Grooming Unscented Pet Wipes 100s", 1),
        ],
    },
]


def seed_sample_store_products(inventory_service):
    """Seed products only and retire old generic sample products."""
    products_by_name = {
        product.name.lower(): product for product in inventory_service.list_products()
    }

    for legacy_name, replacement_product in LEGACY_PRODUCT_REPLACEMENTS.items():
        product_name, price, quantity_on_hand = replacement_product
        legacy_product = products_by_name.get(legacy_name.lower())

        if legacy_product is None:
            continue

        inventory_service.delete_product(legacy_product.product_id)
        products_by_name.pop(legacy_name.lower(), None)

    for product_name, price, quantity_on_hand in SAMPLE_STORE_PRODUCTS:
        if product_name.lower() not in products_by_name:
            product = inventory_service.add_product(product_name, price, quantity_on_hand)
            products_by_name[product.name.lower()] = product


def seed_sample_orders(inventory_service, order_service):
    """Seed sample orders using existing products. Safe to call multiple times."""
    products = inventory_service.list_products()
    product_ids_by_name = {p.name.lower(): p.product_id for p in products}

    for order_data in SAMPLE_ORDERS:
        customer_name, customer_email = order_data["customer"]
        customer = Customer(name=customer_name, email=customer_email)

        cart = {}
        for product_name, quantity in order_data["items"]:
            product_id = product_ids_by_name.get(product_name.lower())
            if product_id:
                cart[product_id] = quantity

        if cart:
            try:
                order_service.checkout(customer, cart)
            except ValueError:
                # Skip if stock is insufficient (already ordered before)
                continue
