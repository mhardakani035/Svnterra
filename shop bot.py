import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    ContextTypes, ConversationHandler
)

# ===== تنظیمات =====
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # توکن ربات خود را اینجا بگذارید

# ===== محصولات =====
PRODUCTS = {
    "p1": {"name": "محصول ۱", "price": 50000, "emoji": "📦"},
    "p2": {"name": "محصول ۲", "price": 80000, "emoji": "🎁"},
    "p3": {"name": "محصول ۳", "price": 120000, "emoji": "⭐"},
}

logging.basicConfig(level=logging.INFO)

# ===== سبد خرید کاربران =====
user_carts: dict[int, dict] = {}

def get_cart(user_id: int) -> dict:
    if user_id not in user_carts:
        user_carts[user_id] = {}
    return user_carts[user_id]

def format_price(price: int) -> str:
    return f"{price:,} تومان"

# ===== منوی اصلی =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🛍 مشاهده محصولات", callback_data="show_products")],
        [InlineKeyboardButton("🛒 سبد خرید", callback_data="show_cart")],
    ]
    await update.message.reply_text(
        "👋 به فروشگاه ما خوش آمدید!\nیک گزینه را انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ===== نمایش محصولات =====
async def show_products(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = []
    for pid, product in PRODUCTS.items():
        btn_text = f"{product['emoji']} {product['name']} — {format_price(product['price'])}"
        keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"product_{pid}")])
    keyboard.append([InlineKeyboardButton("🏠 بازگشت", callback_data="back_home")])

    await query.edit_message_text(
        "📋 لیست محصولات:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ===== صفحه محصول =====
async def show_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    pid = query.data.replace("product_", "")
    product = PRODUCTS.get(pid)
    if not product:
        await query.edit_message_text("محصول پیدا نشد.")
        return

    keyboard = [
        [InlineKeyboardButton("➕ افزودن به سبد", callback_data=f"add_{pid}")],
        [InlineKeyboardButton("🔙 بازگشت به محصولات", callback_data="show_products")],
    ]
    text = (
        f"{product['emoji']} *{product['name']}*\n"
        f"💰 قیمت: {format_price(product['price'])}"
    )
    await query.edit_message_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ===== افزودن به سبد =====
async def add_to_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("✅ به سبد اضافه شد!")

    pid = query.data.replace("add_", "")
    user_id = query.from_user.id
    cart = get_cart(user_id)
    cart[pid] = cart.get(pid, 0) + 1

# ===== نمایش سبد خرید =====
async def show_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    cart = get_cart(user_id)

    if not cart:
        keyboard = [[InlineKeyboardButton("🛍 مشاهده محصولات", callback_data="show_products")]]
        await query.edit_message_text(
            "🛒 سبد خرید شما خالی است.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    total = 0
    lines = ["🛒 *سبد خرید شما:*\n"]
    keyboard = []

    for pid, qty in cart.items():
        product = PRODUCTS[pid]
        subtotal = product["price"] * qty
        total += subtotal
        lines.append(f"{product['emoji']} {product['name']} × {qty} = {format_price(subtotal)}")
        keyboard.append([
            InlineKeyboardButton(f"➖ {product['name']}", callback_data=f"remove_{pid}")
        ])

    lines.append(f"\n💳 *جمع کل: {format_price(total)}*")

    keyboard += [
        [InlineKeyboardButton("✅ ثبت سفارش", callback_data="checkout")],
        [InlineKeyboardButton("🗑 خالی کردن سبد", callback_data="clear_cart")],
        [InlineKeyboardButton("🏠 بازگشت", callback_data="back_home")],
    ]

    await query.edit_message_text(
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ===== حذف از سبد =====
async def remove_from_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    pid = query.data.replace("remove_", "")
    user_id = query.from_user.id
    cart = get_cart(user_id)

    if pid in cart:
        if cart[pid] > 1:
            cart[pid] -= 1
        else:
            del cart[pid]

    await show_cart(update, context)

# ===== خالی کردن سبد =====
async def clear_cart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("🗑 سبد خالی شد.")
    user_carts[query.from_user.id] = {}
    await show_cart(update, context)

# ===== ثبت سفارش =====
async def checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    cart = get_cart(user_id)

    if not cart:
        await query.edit_message_text("سبد خرید خالی است!")
        return

    total = sum(PRODUCTS[pid]["price"] * qty for pid, qty in cart.items())

    # اینجا می‌توانید درگاه پرداخت (مثل زرین‌پال) را متصل کنید
    await query.edit_message_text(
        f"✅ سفارش شما ثبت شد!\n\n"
        f"💳 مبلغ قابل پرداخت: {format_price(total)}\n\n"
        f"🔗 لینک پرداخت: [اینجا کلیک کنید](https://your-payment-link.com)\n\n"
        f"پس از پرداخت، سفارش شما پردازش خواهد شد. 🙏",
        parse_mode="Markdown"
    )
    user_carts[user_id] = {}

# ===== بازگشت به خانه =====
async def back_home(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton("🛍 مشاهده محصولات", callback_data="show_products")],
        [InlineKeyboardButton("🛒 سبد خرید", callback_data="show_cart")],
    ]
    await query.edit_message_text(
        "👋 به فروشگاه ما خوش آمدید!\nیک گزینه را انتخاب کنید:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ===== اجرای ربات =====
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(show_products, pattern="^show_products$"))
    app.add_handler(CallbackQueryHandler(show_cart, pattern="^show_cart$"))
    app.add_handler(CallbackQueryHandler(show_product, pattern="^product_"))
    app.add_handler(CallbackQueryHandler(add_to_cart, pattern="^add_"))
    app.add_handler(CallbackQueryHandler(remove_from_cart, pattern="^remove_"))
    app.add_handler(CallbackQueryHandler(clear_cart, pattern="^clear_cart$"))
    app.add_handler(CallbackQueryHandler(checkout, pattern="^checkout$"))
    app.add_handler(CallbackQueryHandler(back_home, pattern="^back_home$"))

    print("✅ ربات در حال اجراست...")
    app.run_polling()

if __name__ == "__main__":
    main()
