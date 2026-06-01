# orders/email_utils.py
# Handles all email sending for MediLink orders
# Uses Django's built-in email system with Gmail SMTP
# No third-party library needed — works out of the box

from django.core.mail import EmailMultiAlternatives
from django.conf import settings


def _send_email(subject, to_email, text_body, html_body):
    """
    Internal helper — sends an email with both plain text and HTML versions.
    Email clients that don't support HTML will show the plain text version.
    """
    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[to_email],
        )
        msg.attach_alternative(html_body, "text/html")
        msg.send()
        return True
    except Exception as e:
        # Never let email failure crash the order flow
        # Log it but don't raise
        print(f"[MediLink Email Error] Failed to send to {to_email}: {e}")
        return False


# ── EMAIL 1: ORDER CONFIRMATION ───────────────────────────────────────────────
def send_order_confirmation(order):
    """
    Sent immediately when customer places an order.
    Contains: order summary, items list, total, delivery address, COD note.
    """
    from orders.models import OrderItem

    items = OrderItem.objects.filter(order=order).select_related('medicine')
    customer = order.user

    # Build items rows for HTML email
    items_rows_html = ""
    items_rows_text = ""
    for item in items:
        subtotal = item.quantity * item.unit_price
        items_rows_html += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #eef2f8;font-size:14px;color:#2d3748;">{item.medicine.name}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #eef2f8;font-size:14px;color:#2d3748;text-align:center;">{item.quantity}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #eef2f8;font-size:14px;color:#2d3748;text-align:right;">Rs {item.unit_price}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #eef2f8;font-size:14px;font-weight:600;color:#1a2340;text-align:right;">Rs {subtotal}</td>
        </tr>"""
        items_rows_text += f"  - {item.medicine.name} x{item.quantity} @ Rs {item.unit_price} = Rs {subtotal}\n"

    subject = f"✅ Order Confirmed — MediLink Order #{order.id}"

    # ── PLAIN TEXT VERSION ────────────────────────────────────────────────────
    text_body = f"""
Hi {customer.username},

Your MediLink order has been confirmed! 🎉

ORDER DETAILS
─────────────────────────────
Order ID:    #{order.id}
Date:        {order.created_at.strftime('%d %b %Y, %I:%M %p')}
Payment:     Cash on Delivery (COD)
Status:      Pending

ITEMS ORDERED
─────────────────────────────
{items_rows_text}
Total Amount: Rs {order.total_price}

DELIVERY ADDRESS
─────────────────────────────
{order.delivery_address or 'Not provided'}

PAYMENT INSTRUCTIONS
─────────────────────────────
This is a Cash on Delivery order. Please keep Rs {order.total_price}
ready to pay when our rider arrives at your door.

Our pharmacy team will review your order shortly and dispatch it as soon as possible.
You will receive another email when your order is dispatched.

Need help? Contact us at support@medilink.pk or call +92 300 123 4567

Thank you for choosing MediLink!
The MediLink Team 💊
"""

    # ── HTML VERSION ──────────────────────────────────────────────────────────
    html_body = f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Order Confirmed — MediLink</title>
</head>
<body style="margin:0;padding:0;background:#f7f9fc;font-family:'Segoe UI',Arial,sans-serif;">

  <!-- Wrapper -->
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f7f9fc;padding:32px 16px;">
    <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;">

      <!-- Header -->
      <tr>
        <td style="background:linear-gradient(135deg,#1a2340,#2f80ed);border-radius:12px 12px 0 0;padding:28px 32px;text-align:center;">
          <div style="font-size:32px;margin-bottom:6px;">💊</div>
          <div style="font-size:22px;font-weight:800;color:#ffffff;letter-spacing:-0.3px;">MediLink</div>
          <div style="font-size:12px;color:rgba(255,255,255,0.7);letter-spacing:1px;text-transform:uppercase;margin-top:2px;">Smart Online Pharmacy</div>
        </td>
      </tr>

      <!-- Success Banner -->
      <tr>
        <td style="background:#27ae60;padding:16px 32px;text-align:center;">
          <div style="font-size:18px;font-weight:700;color:#ffffff;">✅ Order Confirmed!</div>
          <div style="font-size:13px;color:rgba(255,255,255,0.9);margin-top:4px;">Your order has been received successfully</div>
        </td>
      </tr>

      <!-- Main Content -->
      <tr>
        <td style="background:#ffffff;padding:28px 32px;">

          <p style="font-size:15px;color:#2d3748;margin:0 0 20px;">
            Hi <strong>{customer.username}</strong>, thank you for your order! 🎉<br>
            Here's a summary of what you ordered:
          </p>

          <!-- Order Meta -->
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#f7f9fc;border-radius:8px;margin-bottom:24px;">
            <tr>
              <td style="padding:16px 20px;">
                <table width="100%" cellpadding="0" cellspacing="0">
                  <tr>
                    <td style="font-size:12px;color:#6b7a99;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;padding-bottom:4px;">Order ID</td>
                    <td style="font-size:14px;color:#1a2340;font-weight:700;text-align:right;">#{order.id}</td>
                  </tr>
                  <tr>
                    <td style="font-size:12px;color:#6b7a99;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;padding:4px 0;">Order Date</td>
                    <td style="font-size:14px;color:#1a2340;text-align:right;">{order.created_at.strftime('%d %b %Y, %I:%M %p')}</td>
                  </tr>
                  <tr>
                    <td style="font-size:12px;color:#6b7a99;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;padding-top:4px;">Payment Method</td>
                    <td style="text-align:right;"><span style="background:#e8f5e9;color:#27ae60;font-size:12px;font-weight:600;padding:3px 10px;border-radius:20px;">Cash on Delivery</span></td>
                  </tr>
                </table>
              </td>
            </tr>
          </table>

          <!-- Items Table -->
          <div style="font-size:13px;font-weight:700;color:#1a2340;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:10px;">Items Ordered</div>
          <table width="100%" cellpadding="0" cellspacing="0" style="border-radius:8px;overflow:hidden;border:1px solid #eef2f8;margin-bottom:20px;">
            <thead>
              <tr style="background:#1a2340;">
                <th style="padding:10px 12px;font-size:12px;color:#fff;font-weight:600;text-align:left;">Medicine</th>
                <th style="padding:10px 12px;font-size:12px;color:#fff;font-weight:600;text-align:center;">Qty</th>
                <th style="padding:10px 12px;font-size:12px;color:#fff;font-weight:600;text-align:right;">Price</th>
                <th style="padding:10px 12px;font-size:12px;color:#fff;font-weight:600;text-align:right;">Subtotal</th>
              </tr>
            </thead>
            <tbody>
              {items_rows_html}
            </tbody>
            <tfoot>
              <tr style="background:#eef4ff;">
                <td colspan="3" style="padding:12px;font-size:14px;font-weight:700;color:#1a2340;">Total Amount</td>
                <td style="padding:12px;font-size:16px;font-weight:800;color:#2f80ed;text-align:right;">Rs {order.total_price}</td>
              </tr>
            </tfoot>
          </table>

          <!-- Delivery Address -->
          <div style="background:#f7f9fc;border-left:3px solid #2f80ed;border-radius:0 8px 8px 0;padding:14px 16px;margin-bottom:20px;">
            <div style="font-size:12px;color:#6b7a99;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:6px;">📍 Delivery Address</div>
            <div style="font-size:14px;color:#2d3748;">{order.delivery_address or 'Not provided'}</div>
          </div>

          <!-- COD Notice -->
          <div style="background:#fff3e0;border:1px solid #ffe0b2;border-radius:8px;padding:16px 20px;margin-bottom:20px;">
            <div style="font-size:14px;font-weight:700;color:#e65c00;margin-bottom:6px;">💰 Cash on Delivery Instructions</div>
            <div style="font-size:13px;color:#7d4200;line-height:1.6;">
              Please keep <strong>Rs {order.total_price}</strong> ready to hand to our delivery rider when they arrive.
              No advance payment is needed — pay only when you receive your medicines.
            </div>
          </div>

          <!-- What's Next -->
          <div style="font-size:13px;color:#6b7a99;line-height:1.7;">
            <strong style="color:#1a2340;">What happens next?</strong><br>
            1. Our pharmacist will review and prepare your order<br>
            2. You'll receive a dispatch email when it's on the way<br>
            3. Our rider will deliver to your address<br>
            4. Pay cash on delivery — done! ✅
          </div>
        </td>
      </tr>

      <!-- Footer -->
      <tr>
        <td style="background:#1a2340;border-radius:0 0 12px 12px;padding:20px 32px;text-align:center;">
          <div style="font-size:12px;color:rgba(255,255,255,0.5);line-height:1.8;">
            Questions? Email us at <a href="mailto:support@medilink.pk" style="color:#56ccf2;text-decoration:none;">support@medilink.pk</a>
            or call <a href="tel:+923001234567" style="color:#56ccf2;text-decoration:none;">+92 300 123 4567</a><br>
            © {order.created_at.year} MediLink — Smart Online Pharmacy, Faisalabad, Pakistan
          </div>
        </td>
      </tr>

    </table>
    </td></tr>
  </table>

</body>
</html>
"""

    return _send_email(subject, customer.email, text_body, html_body)


# ── EMAIL 2: ORDER DISPATCHED ─────────────────────────────────────────────────
def send_dispatch_notification(order):
    """
    Sent when pharmacist marks order as 'dispatched'.
    Contains: order ID, estimated delivery, COD reminder.
    """
    customer = order.user
    subject  = f"🚀 Your Order #{order.id} is On Its Way! — MediLink"

    text_body = f"""
Hi {customer.username},

Great news! Your MediLink order #{order.id} has been dispatched! 🚀

Our delivery rider is heading to:
{order.delivery_address or 'Your registered address'}

PAYMENT REMINDER
─────────────────────────────
Please have Rs {order.total_price} ready in cash.
Pay only when your order arrives — Cash on Delivery.

Track your order at: http://localhost:3000/orders

Need help? Contact us at support@medilink.pk

Thank you for choosing MediLink!
The MediLink Team 💊
"""

    html_body = f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0;padding:0;background:#f7f9fc;font-family:'Segoe UI',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f7f9fc;padding:32px 16px;">
    <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;">

      <!-- Header -->
      <tr>
        <td style="background:linear-gradient(135deg,#1a2340,#2f80ed);border-radius:12px 12px 0 0;padding:28px 32px;text-align:center;">
          <div style="font-size:32px;margin-bottom:6px;">💊</div>
          <div style="font-size:22px;font-weight:800;color:#ffffff;">MediLink</div>
          <div style="font-size:12px;color:rgba(255,255,255,0.7);letter-spacing:1px;text-transform:uppercase;margin-top:2px;">Smart Online Pharmacy</div>
        </td>
      </tr>

      <!-- Dispatch Banner -->
      <tr>
        <td style="background:#2f80ed;padding:20px 32px;text-align:center;">
          <div style="font-size:36px;">🚀</div>
          <div style="font-size:20px;font-weight:700;color:#ffffff;margin-top:6px;">Order Dispatched!</div>
          <div style="font-size:13px;color:rgba(255,255,255,0.85);margin-top:4px;">Your medicines are on their way</div>
        </td>
      </tr>

      <!-- Content -->
      <tr>
        <td style="background:#ffffff;padding:28px 32px;">
          <p style="font-size:15px;color:#2d3748;margin:0 0 20px;">
            Hi <strong>{customer.username}</strong>! 🎉<br>
            Your order <strong>#{order.id}</strong> has been dispatched and is heading your way right now!
          </p>

          <!-- Delivery Details -->
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#f7f9fc;border-radius:8px;padding:16px 20px;margin-bottom:20px;">
            <tr>
              <td style="font-size:12px;color:#6b7a99;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;padding-bottom:6px;">📍 Delivering To</td>
            </tr>
            <tr>
              <td style="font-size:14px;color:#2d3748;font-weight:500;">{order.delivery_address or 'Your registered address'}</td>
            </tr>
          </table>

          <!-- COD Reminder -->
          <div style="background:#fff3e0;border:1px solid #ffe0b2;border-radius:8px;padding:16px 20px;margin-bottom:24px;text-align:center;">
            <div style="font-size:13px;color:#7d4200;margin-bottom:6px;">💰 Please have ready:</div>
            <div style="font-size:28px;font-weight:800;color:#e65c00;">Rs {order.total_price}</div>
            <div style="font-size:12px;color:#7d4200;margin-top:4px;">Pay in cash when your rider arrives</div>
          </div>

          <!-- Track Order Button -->
          <div style="text-align:center;margin-bottom:20px;">
            <a href="http://localhost:3000/orders"
               style="display:inline-block;background:linear-gradient(135deg,#2f80ed,#56ccf2);color:#ffffff;text-decoration:none;font-size:14px;font-weight:700;padding:12px 32px;border-radius:8px;">
              📦 Track My Order
            </a>
          </div>

          <div style="font-size:13px;color:#6b7a99;text-align:center;">
            Questions? <a href="mailto:support@medilink.pk" style="color:#2f80ed;">support@medilink.pk</a>
            &nbsp;|&nbsp; <a href="tel:+923001234567" style="color:#2f80ed;">+92 300 123 4567</a>
          </div>
        </td>
      </tr>

      <!-- Footer -->
      <tr>
        <td style="background:#1a2340;border-radius:0 0 12px 12px;padding:16px 32px;text-align:center;">
          <div style="font-size:12px;color:rgba(255,255,255,0.4);">
            © {order.created_at.year} MediLink — Faisalabad, Pakistan
          </div>
        </td>
      </tr>

    </table>
    </td></tr>
  </table>
</body>
</html>
"""

    return _send_email(subject, customer.email, text_body, html_body)


# ── EMAIL 3: ORDER CANCELLED ──────────────────────────────────────────────────
def send_cancellation_email(order):
    """Sent when an order is cancelled by admin/pharmacy."""
    customer = order.user
    subject  = f"❌ Order #{order.id} Cancelled — MediLink"

    text_body = f"""
Hi {customer.username},

Unfortunately your MediLink order #{order.id} has been cancelled.

If you believe this is a mistake or need help, please contact us:
Email: support@medilink.pk
Phone: +92 300 123 4567

We apologise for the inconvenience.

The MediLink Team 💊
"""

    html_body = f"""
<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f7f9fc;font-family:'Segoe UI',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="padding:32px 16px;">
    <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;">
      <tr>
        <td style="background:linear-gradient(135deg,#1a2340,#2f80ed);border-radius:12px 12px 0 0;padding:24px 32px;text-align:center;">
          <div style="font-size:22px;font-weight:800;color:#fff;">💊 MediLink</div>
        </td>
      </tr>
      <tr>
        <td style="background:#e53935;padding:16px 32px;text-align:center;">
          <div style="font-size:18px;font-weight:700;color:#fff;">❌ Order Cancelled</div>
        </td>
      </tr>
      <tr>
        <td style="background:#fff;padding:28px 32px;border-radius:0 0 12px 12px;">
          <p style="font-size:15px;color:#2d3748;">Hi <strong>{customer.username}</strong>,</p>
          <p style="font-size:14px;color:#2d3748;line-height:1.7;">
            Your order <strong>#{order.id}</strong> has been cancelled.<br>
            Since this was a Cash on Delivery order, no payment was charged.
          </p>
          <p style="font-size:14px;color:#2d3748;">
            Need help? Contact us at
            <a href="mailto:support@medilink.pk" style="color:#2f80ed;">support@medilink.pk</a>
          </p>
        </td>
      </tr>
    </table>
    </td></tr>
  </table>
</body>
</html>
"""

    return _send_email(subject, customer.email, text_body, html_body)