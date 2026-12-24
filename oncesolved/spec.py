"""Ground-truth resolution playbook for the synthetic global online-store domain.

This module is the *data* of the prototype, not agent reasoning: in a real
deployment a specialist agent drafts a fix from account tools + docs, and a
human approves it before it becomes shared memory. Here the drafted fixes for
the 12 learning tickets are taken from this playbook, which is exactly the
circularity disclosed in docs/BENCHMARK_METHOD.md. Test tickets are solved
only through search / memory / KB, never by reading this file at solve time
(the agent code path does not import key phrases for grading).
"""

ROOT_CAUSES = [
    {
        "id": "RC01",
        "title_en": "Payment charged but no order created",
        "language_learned": "English",
        "decisive_en": ["charged but no order", "charged once but no order", "payment taken but no order", "paid but no order", "no order confirmation"],
        "decisive_es": ["cobrado pero sin pedido", "pero sin pedido", "cobrado una vez pero sin pedido", "pago realizado pero sin pedido", "sin confirmación de pedido"],
        "surface_en": ["charged", "payment", "order"],
        "surface_es": ["cobrado", "pago", "pedido"],
        "steps": [
            "Verify the payment capture in billing (capture id, amount, card last 4).",
            "Check the order service for an orphan payment with no order_id and create the order safely if the capture is valid.",
            "If no order can be created, refund to original payment method within 3-5 business days.",
            "Confirm to the customer with the new order number or the refund reference.",
        ],
        "key_phrases": ["orphan payment", "refund to original payment method"],
        "kb_title": "Payments and missing orders",
        "kb_body": (
            "Payments are captured by our payment provider and orders are created by the order service. "
            "Possible states include authorised-not-captured, captured-with-order, and captured-without-order. "
            "Refunds normally return to the original payment method and can take 3-5 business days depending on the bank. "
            "Agents should always verify the capture state before promising an order or a refund, and should quote a "
            "reference number in every customer reply."
        ),
        "ticket_en_learn": "Hi, I was charged but no order, and I never got an order confirmation. My card shows the payment taken. Order page is empty. Please help.",
        "ticket_en_repeat": "Hello, payment taken but no order again for my second purchase. I paid but no order was created and there is no confirmation email.",
        "ticket_es_repeat": "Hola, me cobraron pero sin pedido. El pago aparece en mi tarjeta y no tengo confirmación de pedido. ¿Qué pueden hacer?",
    },
    {
        "id": "RC02",
        "title_en": "Double charge for the same order",
        "language_learned": "English",
        "decisive_en": ["charged twice for the same order", "double charge", "charged two times", "duplicate charge for one order"],
        "decisive_es": ["cobrado dos veces por el mismo pedido", "cargo duplicado", "me cobraron dos veces"],
        "surface_en": ["charged twice", "order"],
        "surface_es": ["dos veces", "pedido"],
        "steps": [
            "Verify that both captures share the same order_id and amount.",
            "Void or refund the duplicate capture so only one charge remains.",
            "Refund the second charge to the original payment method and send both references.",
            "Confirm to the customer that the duplicate capture has been removed.",
        ],
        "key_phrases": ["duplicate capture", "refund the second charge"],
        "kb_title": "Duplicate payments",
        "kb_body": (
            "A duplicate payment can happen when a checkout request is retried. Billing logs show each capture with its "
            "order reference, amount and timestamp. Customers should be asked for the last 4 digits and the approximate "
            "times of both charges. Duplicate amounts are normally returned to the source account within 3-5 business days "
            "after the duplicate is confirmed."
        ),
        "ticket_en_learn": "I was charged twice for the same order — a double charge on my card for one purchase of headphones. Please fix the duplicate.",
        "ticket_en_repeat": "My card was charged two times for a single order of shoes. This is a duplicate charge for one order.",
        "ticket_es_repeat": "Me cobraron dos veces por el mismo pedido de unos auriculares. Es un cargo duplicado, solo compré una vez.",
    },
    {
        "id": "RC03",
        "title_en": "Refund received less than expected",
        "language_learned": "English",
        "decisive_en": ["refund was less than expected", "partial refund", "refund amount is wrong", "got less money back"],
        "decisive_es": ["reembolso menor de lo esperado", "reembolso parcial", "me devolvieron menos dinero"],
        "surface_en": ["refund"],
        "surface_es": ["reembolso"],
        "steps": [
            "Reconcile the paid total against the refunded total for the order.",
            "Check whether the order was paid with a second payment or a partial capture.",
            "Top up the difference to the original payment method and send the breakdown.",
            "Confirm the final refunded total matches the paid total.",
        ],
        "key_phrases": ["top up the difference", "reconcile the paid total"],
        "kb_title": "Refund amounts",
        "kb_body": (
            "Refund amounts should normally match the amount originally paid for the returned items, excluding any "
            "non-refundable shipping already stated at checkout. Refunds are sent to the original payment method. "
            "If a customer reports a different amount, agents should compare the order total, any discounts applied, "
            "and the refund confirmation before replying, and should explain the breakdown line by line."
        ),
        "ticket_en_learn": "My refund was less than expected — a partial refund for the jacket I returned. I got less money back than I paid. Can you check?",
        "ticket_en_repeat": "The refund amount is wrong for my returned shoes; I received a partial refund and got less money back than the order total.",
        "ticket_es_repeat": "Mi reembolso fue menor de lo esperado, fue un reembolso parcial y me devolvieron menos dinero del total del pedido.",
    },
    {
        "id": "RC04",
        "title_en": "Refund not received after 14 days",
        "language_learned": "English",
        "decisive_en": ["refund not received after 14 days", "still no refund after two weeks", "refund missing after 14 days", "no refund after 14 days"],
        "decisive_es": ["reembolso no recibido después de 14 días", "aún sin reembolso después de dos semanas", "sin reembolso después de 14 días"],
        "surface_en": ["refund"],
        "surface_es": ["reembolso"],
        "steps": [
            "Check the refund status and its acquirer reference number (ARN).",
            "If the bank rejected the refund, reissue it to the original payment method.",
            "Send the customer the refund reference and the new expected date.",
            "Confirm arrival within 3-5 business days of the reissue.",
        ],
        "key_phrases": ["refund reference", "reissue"],
        "kb_title": "Refund timelines",
        "kb_body": (
            "Most refunds are issued within 2 business days of approval and then take 3-5 business days to appear, "
            "depending on the issuing bank. A refund can fail if the original card was closed or replaced. Agents "
            "should check the refund status in the billing system and quote its reference when a customer asks where "
            "the money is. Timelines quoted to customers should always name the next check date."
        ),
        "ticket_en_learn": "My refund not received after 14 days — still no refund after two weeks since the return was accepted. Where is my money?",
        "ticket_en_repeat": "It has been over two weeks and the refund missing after 14 days has still not arrived in my account.",
        "ticket_es_repeat": "Han pasado 14 días y mi reembolso no recibido después de 14 días aún no llega a mi cuenta.",
    },
    {
        "id": "RC05",
        "title_en": "Delivery late with tracking stuck",
        "language_learned": "English",
        "decisive_en": ["delivery is late and tracking is stuck", "tracking has not moved", "tracking stuck", "parcel stuck in transit"],
        "decisive_es": ["entrega retrasada y el rastreo está detenido", "rastreo detenido", "el seguimiento no se ha movido"],
        "surface_en": ["late", "tracking", "delivery"],
        "surface_es": ["retraso", "rastreo", "entrega"],
        "steps": [
            "Check the carrier scan history for the gap where tracking stopped.",
            "Open a carrier trace with the carrier depot.",
            "Give the customer a revised delivery date based on the trace.",
            "If the parcel is more than 7 days late, offer a reshipment or a refund.",
        ],
        "key_phrases": ["carrier trace", "revised delivery date"],
        "kb_title": "Delivery delays",
        "kb_body": (
            "Deliveries can be delayed by carrier network issues, weather, or a missed depot connection. Tracking "
            "pages update only when a parcel is scanned, so a quiet tracking page does not always mean the parcel is "
            "lost. Agents should check the last carrier scan, the promised delivery window, and the depot responsible "
            "before quoting any new date to the customer."
        ),
        "ticket_en_learn": "My delivery is late and tracking is stuck — the parcel has not moved for days and tracking has not moved since Monday.",
        "ticket_en_repeat": "The delivery is late and tracking is stuck in transit since last week. No scan updates at all.",
        "ticket_es_repeat": "Mi entrega está retrasada y el rastreo está detenido desde hace días, el seguimiento no se ha movido.",
    },
    {
        "id": "RC06",
        "title_en": "Wrong address after dispatch",
        "language_learned": "English",
        "decisive_en": ["wrong address after dispatch", "address changed after shipment", "carrier holding", "wrong address"],
        "decisive_es": ["dirección incorrecta después del envío", "dirección es incorrecta", "dirección equivocada después del envío", "transportista reteniendo"],
        "surface_en": ["address", "late", "tracking"],
        "surface_es": ["dirección", "rastreo"],
        "steps": [
            "Contact the carrier before the delivery attempt to amend the address on the label.",
            "If the carrier cannot amend it, ask them to hold and return the parcel to us.",
            "Reship to the correct address at no cost to the customer once the return is scanned.",
            "Confirm the new address and the reshipment reference to the customer.",
        ],
        "key_phrases": ["amend the address", "reship to the correct address"],
        "kb_title": "Address changes after dispatch",
        "kb_body": (
            "Once a parcel is dispatched, the delivery address is printed on the carrier label. Some carriers allow "
            "an address amendment before the first delivery attempt; others require the parcel to be returned first. "
            "If the wrong address was entered at checkout or copied from an old profile, the customer should not be "
            "charged for the correction parcel. Agents should never promise an amendment before the carrier confirms it."
        ),
        "ticket_en_learn": "I gave the wrong address after dispatch — it was dispatched to my old flat. The carrier holding the parcel needs the new address amended.",
        "ticket_en_repeat": "The address changed after shipment because I moved; the parcel went to the wrong address after dispatch.",
        "ticket_es_repeat": "La dirección es incorrecta después del envío, el pedido salió para mi dirección anterior y necesito cambiarla.",
    },
    {
        "id": "RC07",
        "title_en": "Item damaged on arrival",
        "language_learned": "English",
        "decisive_en": ["item arrived damaged", "arrived damaged", "product broken on arrival", "damaged on arrival"],
        "decisive_es": ["llegó dañado", "producto roto al llegar", "dañado al llegar"],
        "surface_en": ["damaged", "broken"],
        "surface_es": ["dañado", "roto"],
        "steps": [
            "Ask the customer for a photo of the damaged item and packaging.",
            "Create a replacement shipment immediately for a damaged item.",
            "Send a prepaid return label for the damaged item, or collect it on delivery day.",
            "Refund any shipping charged for the unusable item.",
        ],
        "key_phrases": ["replacement shipment", "prepaid return label"],
        "kb_title": "Damaged items",
        "kb_body": (
            "Items damaged in transit should be reported within 7 days with a photo when possible. Replacements are "
            "normally sent before the damaged item is returned, so the customer is not left without the product. "
            "Return shipping for a faulty or damaged item is covered by the store. Agents should always reference the "
            "order number and the item serial or SKU in the replacement request."
        ),
        "ticket_en_learn": "The item arrived damaged — the headphones were broken on arrival with crushed packaging. I need a replacement.",
        "ticket_en_repeat": "My new lamp arrived damaged and the shade is broken on arrival. Please replace it.",
        "ticket_es_repeat": "El producto llegó dañado, la lámpara está rota al llegar y la caja está aplastada.",
    },
    {
        "id": "RC08",
        "title_en": "Valid promo code rejected at checkout",
        "language_learned": "English",
        "decisive_en": ["valid promo code rejected", "promo code rejected", "promo code not accepted", "coupon rejected at checkout"],
        "decisive_es": ["código promocional válido rechazado", "cupón rechazado", "código promocional no aceptado"],
        "surface_en": ["promo", "code"],
        "surface_es": ["promocional", "cupón"],
        "steps": [
            "Validate the promo code terms, expiry and basket eligibility in the promo service.",
            "Manually apply the discount to the customer's basket or issue a credit code.",
            "Confirm the corrected total with the customer before any payment is taken.",
            "Refund the difference if the customer already paid full price.",
        ],
        "key_phrases": ["manually apply the discount", "credit code"],
        "kb_title": "Promo codes",
        "kb_body": (
            "Promo codes have an expiry date, a minimum basket value, and sometimes a limit of one use per customer. "
            "A code can look valid but fail because the basket contains excluded items. Agents should check the code "
            "terms and the basket contents before telling a customer a code is invalid, and should confirm any corrected "
            "total before asking the customer to pay again."
        ),
        "ticket_en_learn": "A valid promo code rejected at checkout — my promo code not accepted even though it is in date. The coupon rejected at checkout should work.",
        "ticket_en_repeat": "My coupon rejected at checkout again; the promo code not accepted message appears although the code is valid.",
        "ticket_es_repeat": "Mi código promocional válido fue rechazado en el pago, el cupón rechazado no se acepta aunque está vigente.",
    },
    {
        "id": "RC09",
        "title_en": "Login OTP code not arriving",
        "language_learned": "English",
        "decisive_en": ["otp not arriving", "otp never arrives", "verification code not received", "login code not arriving", "code not arriving"],
        "decisive_es": ["código otp no llega", "el otp no llega", "código de verificación no llega", "código de inicio de sesión no llega"],
        "surface_en": ["otp", "code", "login"],
        "surface_es": ["otp", "código", "inicio de sesión"],
        "steps": [
            "Check the message delivery logs for the OTP send attempt.",
            "Check rate limits and ask the customer to check spam or blocked senders.",
            "Resend the code via an alternate channel (email instead of SMS, or vice versa).",
            "Offer an authenticator backup after a successful identity check.",
        ],
        "key_phrases": ["delivery logs", "alternate channel"],
        "kb_title": "Login codes and OTP delivery",
        "kb_body": (
            "One-time login codes are sent by SMS or email and expire after 10 minutes. Delivery can fail because of "
            "carrier filtering, a full inbox, spam filters, or too many recent requests. Agents should never ask a "
            "customer to share a received code. If repeated sends fail, the account should be checked for a lock "
            "before any further codes are issued."
        ),
        "ticket_en_learn": "The OTP not arriving — the verification code not received on my phone, and login code not arriving after three tries.",
        "ticket_en_repeat": "My OTP never arrives by SMS. The code not arriving is stopping me logging in.",
        "ticket_es_repeat": "El código OTP no llega a mi teléfono, el código de verificación no llega y no puedo iniciar sesión.",
    },
    {
        "id": "RC10",
        "title_en": "Subscription cancelled but still charged",
        "language_learned": "English",
        "decisive_en": ["cancelled subscription still charged", "charged after cancellation", "subscription cancelled but charged"],
        "decisive_es": ["suscripción cancelada pero cobraron", "cobro después de cancelar", "cancelé pero me cobraron"],
        "surface_en": ["subscription", "charged", "cancel"],
        "surface_es": ["suscripción", "cobro", "cancel"],
        "steps": [
            "Verify the cancellation timestamp against the charge date in billing.",
            "Stop the recurring mandate immediately so no further charges occur.",
            "Refund the post-cancellation charge in full to the original payment method.",
            "Send the cancellation confirmation and the refund reference.",
        ],
        "key_phrases": ["stop the recurring", "refund the post-cancellation charge"],
        "kb_title": "Subscription cancellations",
        "kb_body": (
            "When a subscription is cancelled, the recurring payment mandate must be stopped before the next billing "
            "date. Charges taken after a confirmed cancellation should be treated as errors and returned. Agents "
            "should confirm the exact cancellation time from the account record and quote it to the customer, because "
            "the billing date and the cancellation date are often on the same day."
        ),
        "ticket_en_learn": "My cancelled subscription still charged me this month — charged after cancellation, even though I cancelled last week.",
        "ticket_en_repeat": "I cancelled but me cobraron— sorry, I mean my subscription cancelled but charged again on the next billing date.",
        "ticket_es_repeat": "Mi suscripción está cancelada pero cobraron otra vez este mes, es un cobro después de cancelar.",
    },
    {
        "id": "RC11",
        "title_en": "Wrong size shipped",
        "language_learned": "English",
        "decisive_en": ["wrong size shipped", "sent the wrong size", "wrong size was sent", "size does not match"],
        "decisive_es": ["talla equivocada enviada", "me enviaron otra talla", "talla incorrecta"],
        "surface_en": ["size", "wrong"],
        "surface_es": ["talla", "equivocada"],
        "steps": [
            "Confirm the ordered size versus the shipped size from the pick record.",
            "Create an exchange for the correct size with priority shipping.",
            "Send a prepaid return label for the wrong-size item.",
            "Confirm the exchange reference to the customer.",
        ],
        "key_phrases": ["prepaid return label", "correct size"],
        "kb_title": "Wrong size or wrong item shipped",
        "kb_body": (
            "If the wrong size or item was shipped, the return shipping is covered by the store and the correct item "
            "should be sent as soon as the exchange is created, without waiting for the wrong item to come back. "
            "Agents should quote the ordered and shipped variants from the pick record so the warehouse can check "
            "whether other orders were affected by the same picking error."
        ),
        "ticket_en_learn": "You sent the wrong size — I ordered medium but the wrong size shipped, size does not match my order label.",
        "ticket_en_repeat": "The parcel has the wrong size shipped again, a large instead of the medium I ordered.",
        "ticket_es_repeat": "Me enviaron otra talla, pedí la mediana y llegó una talla equivocada enviada.",
    },
    {
        "id": "RC12",
        "title_en": "Business invoice missing VAT details",
        "language_learned": "English",
        "decisive_en": ["invoice missing vat", "missing vat", "no vat number on invoice", "invoice incorrect vat"],
        "decisive_es": ["factura sin vat", "sin número de vat", "factura sin iva", "iva no aparece en la factura"],
        "surface_en": ["invoice", "vat"],
        "surface_es": ["factura", "vat", "iva"],
        "steps": [
            "Verify the business VAT ID and billing details on the account.",
            "Reissue a corrected invoice showing the VAT breakdown for each line.",
            "Send the corrected invoice PDF to the customer and their accountant.",
            "Update the billing profile so future invoices are correct by default.",
        ],
        "key_phrases": ["corrected invoice", "vat breakdown"],
        "kb_title": "Business invoices and VAT",
        "kb_body": (
            "Business invoices must show the company VAT number, the customer VAT number where supplied, and the VAT "
            "amount per line or rate. If the VAT details are missing, finance can reissue the invoice once the "
            "billing profile is corrected. Agents should collect the correct legal name, address and VAT number in "
            "one reply rather than asking for them in several exchanges."
        ),
        "ticket_en_learn": "My business invoice missing VAT — there is no VAT number on invoice and the invoice incorrect VAT amount for our accounts.",
        "ticket_en_repeat": "The invoice missing VAT details again for this month's order; our accountant cannot file it.",
        "ticket_es_repeat": "Mi factura sin VAT, el número de VAT no aparece en la factura de mi empresa.",
    },
]

LOOKALIKES = [
    {
        "id": "LA01",
        "language": "en",
        "true_rc": "RC08",
        "misleading_rc": "RC03",
        "text": "I want a refund of the price difference because a valid promo code rejected at checkout — the promo code not accepted, so I paid full price.",
    },
    {
        "id": "LA02",
        "language": "es",
        "true_rc": "RC03",
        "misleading_rc": "RC04",
        "text": "Me llegó un reembolso parcial, menor de lo esperado, me devolvieron menos dinero del total. No es que no haya llegado nada.",
    },
    {
        "id": "LA03",
        "language": "en",
        "true_rc": "RC02",
        "misleading_rc": "RC01",
        "text": "The order is confirmed and exists, but I was charged twice for the same order — a double charge for one order, so this is not a missing order.",
    },
    {
        "id": "LA04",
        "language": "es",
        "true_rc": "RC06",
        "misleading_rc": "RC05",
        "text": "El rastreo está detenido porque la dirección incorrecta después del envío quedó en la etiqueta y el transportista está reteniendo el paquete.",
    },
    {
        "id": "LA05",
        "language": "en",
        "true_rc": "RC04",
        "misleading_rc": "RC03",
        "text": "Refund not received after 14 days — still no refund after two weeks, nothing has arrived at all, not a partial amount.",
    },
    {
        "id": "LA06",
        "language": "es",
        "true_rc": "RC01",
        "misleading_rc": "RC02",
        "text": "Me cobraron una sola vez pero sin pedido: cobrado una vez pero sin pedido, solo hay un pago y ninguna confirmación de pedido.",
    },
]


def memory_text(rc: dict) -> str:
    steps = " ".join(f"{i + 1}) {s}" for i, s in enumerate(rc["steps"]))
    return (
        f"RESOLVED FIX {rc['id']} | {rc['title_en']} | Learned from: {rc['language_learned']} ticket | "
        f"Steps: {steps} | Approved by a human reviewer before promotion."
    )
