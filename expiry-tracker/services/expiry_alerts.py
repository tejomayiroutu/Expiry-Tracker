"""Build and send (or print) expiry digest emails using Flask-Mail."""

from flask_mail import Message

from extensions import db, mail
from models.user import User
from services.expiry_service import expiry_window, soon_products_by_user_id


def _format_product_lines(products):
    lines = []
    for p in products:
        cat = p.category.name if p.category else "—"
        lines.append(
            f"  - {p.name} | expiry {p.expiry_date.isoformat()} | qty {p.quantity} | {cat}"
        )
    return "\n".join(lines) if lines else "  (none)"


def send_daily_expiry_digests(app):
    """
    Run inside Flask application context (see scheduler setup).
    For each user with at least one soon-to-expire product, send one email.
    """
    with app.app_context():
        today, week_end = expiry_window()
        grouped = soon_products_by_user_id()
        console = app.config.get("MAIL_CONSOLE", True)

        for user_id, products in grouped.items():
            user = db.session.get(User, user_id)
            if user is None or not user.email:
                continue

            body = (
                f"Hello,\n\n"
                f"This is your Expiry Tracker digest for {today.isoformat()}.\n"
                f"Products expiring on or before {week_end.isoformat()} "
                f"(next 7 days, same rule as your dashboard):\n\n"
                f"{_format_product_lines(products)}\n\n"
                f"- Expiry Tracker\n"
            )
            subject = f"[Expiry Tracker] {len(products)} product(s) expiring within 7 days"

            msg = Message(
                subject=subject,
                recipients=[user.email],
                body=body,
            )

            if console:
                print("\n" + "=" * 72)
                print("[MAIL_CONSOLE] Email would be sent via SMTP if MAIL_CONSOLE=false")
                print(f"To: {user.email}")
                print(f"Subject: {subject}")
                print(body)
                print("=" * 72 + "\n")
            else:
                mail.send(msg)
