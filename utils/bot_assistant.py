"""Zero-cost, offline rule-based Camp Help Bot for STEM Bootcamp 2027."""

from __future__ import annotations

import re

from utils.constants import (
    CAMP_ACTIVITIES_GROUPS,
    CAMP_VENUES,
    CODE_BUDDY_PILLARS,
    CONTACT_NUMBER,
    DEFAULT_PHONE_PREFIX,
    EVENT_NAME,
    GUIDANCE_CONTACT_NAME,
    GUIDANCE_WHATSAPP_NUMBER,
    GUIDANCE_WHATSAPP_URL,
    OFFICIAL_SENDER_EMAIL,
    PAYMENT_CODE,
    PAYMENT_NETWORK,
    PAYMENT_RECIPIENT,
    PAYMENT_TRANSACTION_ID_LENGTH,
    PAYMENT_USSD,
    PROGRAMME,
    REGISTRATION_FEE_UGX,
    SECONDARY_CONTACT_NUMBER,
    VOLUNTEER_ROLES,
)
from utils.google_sheets import GoogleSheetsError, get_registration_for_payment
from utils.validation import is_valid_email, normalize_email

EMAIL_SEARCH_PATTERN = re.compile(
    r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
)

ADMIN_DATA_GUARD_PATTERN = re.compile(
    r"("
    r"\bhow\s+many\b.*\b(students?|people|persons?|participants?|learners?|kids?|campers?|attendees?|registrations?|registered|signed\s*up|paid|confirmed|pending|rejected|kitovu|nagalama|volunteers?|projects?|slots?|seats?|spaces?)\b"
    r"|\bhow\s+many\s+(have\s+|are\s+)?(registered|signed\s*up|paid|confirmed|enrolled|attending|coming)\b"
    r"|\b(total|number\s+of|count\s+of|summary\s+of)\s+(all\s+)?(students?|people|participants?|registrations?|payments?|paid|confirmed|pending|rejected|money|revenue|fees|income|amount\s+collected)\b"
    r"|\b(total\s+registrations?|registration\s+count|enrollment\s+count|participant\s+count)\b"
    r"|\bhow\s+much\b.*\b(collected|raised|revenue|made\s+so\s+far|total\s+paid|total\s+fees)\b"
    r"|\b(who\s+(has|have|all)\s+(registered|paid|signed\s*up)|who\s+(registered|paid)|who\s+(is|are)\s+(attending|coming|registered|signed\s*up|enrolled)|show\s+me\s+(all\s+)?(students?|participants?|registrations?|everyone)|(?:give|send|tell)\s+me\s+(the\s+)?(list|names?|emails?|phone\s+numbers?|contacts?|records?|count|total))\b"
    r"|\b(student\s+list|participant\s+list|all\s+registrations|all\s+students|all\s+participants|all\s+payments|other\s+students?|someone\s+else'?s\s+(status|details|record|phone|email))\b"
    r"|\b(google\s+sheet|spreadsheet|database|csv|excel|export\s+(data|all|registrations|pdf)|roster|attendance\s+list|venue\s+report|admin\s+report|all\s+receipts|statistics|stats|analytics|headcount)\b"
    r")"
)

ADMIN_ACCESS_GUARD_PATTERN = re.compile(
    r"("
    r"\b(admin\s+password|administrator\s+password|what\s+is\s+(the\s+)?password|passcode|secrets?\.toml|service\s+account|smtp|gmail\s+password|app\s+password|api\s+key|credentials?)\b"
    r"|\b(admin\s+dashboard|admin\s+panel|admin\s+portal|admin\s+page|admin\s+login|admin\s+access|bypass\s+admin|log\s*in\s+as\s+admin)\b"
    r"|\bmark\s+(?:a\s+student|someone|this|it|them|payment|registration)?\s*as\s+(confirmed|paid|rejected)\b"
    r"|\b(approve|reject|delete|remove)\s+(a|the|this|all|student'?s?|participant'?s?)?\s*(payment|registration|record)\b"
    r"|\bverify\s+payments?\s+as\s+admin\b"
    r")"
)

QUICK_PROMPTS: list[tuple[str, str]] = [
    ("Venues, dates & fees", "What are the camp venues, dates, and fees?"),
    ("How to pay (Airtel Money)", "How do I pay with Airtel Money (*185*9# ID 6701543)?"),
    ("Step-by-step registration", "Guide me step-by-step on how to register."),
    ("Check my status", "How do I check my registration and payment status?"),
    ("Receipt, QR & Spam folder", "Where do I get my PDF receipt and verification email?"),
    ("STEM tracks & activities", "What will students learn and what games or projects are included?"),
]


def bot_welcome_message() -> str:
    return (
        f"Hello! I am the **{EVENT_NAME} Help Bot** (free & instant — no external AI account needed).\n\n"
        "You can tap a topic above or ask me about:\n"
        "- **Venues, Dates & Fee** (Kitovu & Nagalama, UGX 150,000)\n"
        "- **Airtel Money Payment** (`*185*9#`, Pay Code **`6701543`**)\n"
        "- **Step-by-Step Registration** (including `+256` phone number)\n"
        "- **Live Status & PDF Receipt Lookup** — just type your **registered email address** right here!\n"
        f"- **Human Help**: WhatsApp **{GUIDANCE_CONTACT_NAME}** at `+256 {GUIDANCE_WHATSAPP_NUMBER[1:4]} {GUIDANCE_WHATSAPP_NUMBER[4:7]} {GUIDANCE_WHATSAPP_NUMBER[7:]}`"
    )


def _format_ug_display(local_phone: str) -> str:
    digits = re.sub(r"\D+", "", local_phone)
    if digits.startswith("0") and len(digits) == 10:
        sub = digits[1:]
        return f"+256 {sub[:3]} {sub[3:6]} {sub[6:]}"
    return local_phone


def _has_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(
        re.search(rf"(?<!\w){re.escape(keyword)}(?!\w)", text)
        for keyword in keywords
    )


def _admin_data_restricted_reply() -> str:
    return (
        "**Admin-Only Information (Privacy Protected)**\n\n"
        "Registration counts, participant lists, student phone numbers or emails, payment totals, "
        "and venue reports are confidential and reserved strictly for authorized **STEM Academy Administrators**.\n\n"
        "- **Administrators:** Click **← Back**, choose **Admin** in the top header bar, and sign in with your administrator password to view live totals, participant records, and PDF reports.\n"
        "- **Students & Parents:** To protect student privacy, this chat can only check **your own individual registration** — simply enter your **registered email address** below."
    )


def _admin_access_restricted_reply() -> str:
    return (
        "**Restricted Administrator Access**\n\n"
        "Administrator passwords, system credentials, and payment approval controls are restricted to "
        "authorized STEM Academy staff and cannot be viewed or performed through this public chat.\n\n"
        "- **Authorized staff:** Use **← Back** and click **Admin** in the top header bar to sign in securely.\n"
        "- **Students & Parents:** If you have already registered and paid via Airtel Money (`*185*9#`, ID `6701543`), "
        "enter your **registered email address** here to check your personal verification status."
    )


def _lookup_status_reply(email_candidate: str) -> tuple[str, dict[str, str] | None]:
    email = normalize_email(email_candidate)
    if not is_valid_email(email):
        return (
            "That email address does not look complete. Please enter the full registered email "
            "(for example `student@example.com`).",
            None,
        )

    try:
        record = get_registration_for_payment(email)
    except GoogleSheetsError:
        return (
            "I could not reach the live registrations sheet right now. Please try again in a moment, "
            "or open **Register / Payment Status -> Check Status / Submit Payment**.\n\n"
            f"If urgent, WhatsApp **{GUIDANCE_CONTACT_NAME}** on `{_format_ug_display(GUIDANCE_WHATSAPP_NUMBER)}`.",
            None,
        )

    if not record:
        return (
            f"No registration was found for **`{email}`**.\n\n"
            "- Double-check the email spelling.\n"
            "- If you have not registered yet, click **← Back**, open **Register / Payment Status**, and select **New Registration**.\n"
            f"- Need help finding your record? Message **{GUIDANCE_CONTACT_NAME}** on WhatsApp (`{_format_ug_display(GUIDANCE_WHATSAPP_NUMBER)}`).",
            None,
        )

    status = str(record.get("Payment Status", "Not Submitted") or "Not Submitted").strip()
    reg_id = str(record.get("Registration ID", "")).strip() or "Pending"
    full_name = str(record.get("Full Name", "")).strip() or "Participant"
    phone = str(record.get("Phone Number", "")).strip() or "Not recorded"
    venue = str(record.get("Camp Venue", "")).strip() or "Not specified"
    dates = str(record.get("Camp Dates", "")).strip() or "January 2027"
    reference = str(record.get("Payment Reference", "")).strip() or "Not submitted yet"
    notes = str(record.get("Verification Notes", "")).strip()

    summary = (
        f"**Registration Found for `{email}`**\n"
        f"- **Student:** {full_name}\n"
        f"- **Registration ID:** `{reg_id}`\n"
        f"- **Phone:** `{phone}`\n"
        f"- **Camp Venue:** {venue} ({dates})\n"
        f"- **Payment Status:** **{status}**\n"
        f"- **Transaction ID:** `{reference}`\n\n"
    )

    if status == "Confirmed":
        reply = (
            summary
            + "Your seat is **Confirmed**! Use the **Download Official Receipt (PDF)** button below "
            "for your official PDF receipt and offline check-in QR code.\n\n"
            f"**Inbox & Spam Tip:** Please also check your email **Inbox** and **Spam/Junk** folder for a message from **`{OFFICIAL_SENDER_EMAIL}`**."
        )
        return reply, record

    if status == "Pending Verification":
        reply = (
            summary
            + "Your 12-digit Airtel Money Transaction ID has been received and is awaiting Admin verification.\n\n"
            f"Once approved, your confirmation will be sent from **`{OFFICIAL_SENDER_EMAIL}`** — "
            "remember to check both your **Inbox** and **Spam/Junk** folder, or check back here with your email to download your QR receipt."
        )
        return reply, None

    if status == "Rejected":
        note_line = f"- **Organizer note:** {notes}\n\n" if notes else ""
        reply = (
            summary
            + "This payment submission could not be verified.\n"
            + note_line
            + "Please open **Check Status / Submit Payment** to submit the correct **12-digit Airtel Money Transaction ID**, "
            f"or WhatsApp **{GUIDANCE_CONTACT_NAME}** at `{_format_ug_display(GUIDANCE_WHATSAPP_NUMBER)}` for assistance."
        )
        return reply, None

    reply = (
        summary
        + f"Your registration is saved, but payment has not been submitted yet (**UGX {REGISTRATION_FEE_UGX:,}**).\n\n"
        "**Next steps to pay:**\n"
        f"1. Dial **`{PAYMENT_USSD}`** on Airtel Money (Airtel only — do not use MTN).\n"
        f"2. Enter Merchant / Business Pay Code **`{PAYMENT_CODE}`** (`{PAYMENT_RECIPIENT}`).\n"
        f"3. Pay **UGX {REGISTRATION_FEE_UGX:,}** and copy the **12-digit Transaction ID** from your SMS.\n"
        "4. Open **Check Status / Submit Payment**, enter your email, and submit the 12-digit ID."
    )
    return reply, None


def reply_to_user(message: str) -> tuple[str, dict[str, str] | None]:
    """Return a helpful deterministic answer and optional confirmed record for PDF download."""
    raw = str(message or "").strip()
    if not raw:
        return "Type a question or enter your registered email address so I can help.", None

    text = raw.casefold()

    # Protect sensitive / admin-only information before any email lookup or topic matching
    if ADMIN_ACCESS_GUARD_PATTERN.search(text):
        return _admin_access_restricted_reply(), None

    if ADMIN_DATA_GUARD_PATTERN.search(text):
        return _admin_data_restricted_reply(), None

    email_match = EMAIL_SEARCH_PATTERN.search(raw)
    if email_match:
        return _lookup_status_reply(email_match.group(0))

    # Receipt, QR, Verification email & Spam folder
    if _has_any(
        text,
        (
            "receipt",
            "receipts",
            "qr",
            "qr code",
            "pdf",
            "spam",
            "junk",
            "gmail",
            "verification email",
            "inbox",
            "ticket",
            "tickets",
            "camp pass",
        ),
    ):
        return (
            "**Official PDF Receipt, QR Code & Verification Email**\n"
            "- Every confirmed participant receives an **Official Payment Receipt (PDF)** containing a scannable **offline check-in QR code** (with Registration ID, Student Name, Phone, School, Venue, and Status).\n"
            f"- Confirmation emails are sent from **`{OFFICIAL_SENDER_EMAIL}`** once an administrator approves your 12-digit Airtel Money payment.\n"
            "- **Important:** Always check both your **Inbox** and your **Spam / Junk** folder for that email.\n\n"
            "Want to download your receipt right now? Type your **registered email address** here to check if your payment is confirmed.",
            None,
        )

    # Check status intent (without an email supplied yet)
    if _has_any(text, ("status", "check my", "approved", "verified", "confirm", "confirmed", "pending", "rejected", "verification")):
        return (
            "**How to Check Your Live Status Here:**\n"
            "Just type your **registered email address** in this chat (for example `student@example.com`), "
            "and I will check your live status right away.\n\n"
            "If your payment is **Confirmed**, I will also give you an instant **Download Official Receipt (PDF)** button right here!\n\n"
            "You can also use the **Register / Payment Status -> Check Status / Submit Payment** page to submit or update your 12-digit Airtel Money Transaction ID.",
            None,
        )

    # Payment / Airtel Money / MTN / Transaction ID
    if _has_any(
        text,
        (
            "pay",
            "paying",
            "paid",
            "payment",
            "payments",
            "airtel",
            "airtel money",
            "185",
            "*185*9#",
            "6701543",
            "merchant",
            "pay code",
            "mtn",
            "momo",
            "transaction",
            "transaction id",
            "reference",
            "ussd",
            "inter-university",
        ),
    ):
        return (
            f"**Airtel Money Payment Guide ({PAYMENT_NETWORK} Only)**\n"
            f"- **Fee:** UGX {REGISTRATION_FEE_UGX:,} per participant\n"
            f"- **USSD Code:** Dial **`{PAYMENT_USSD}`** on your Airtel line\n"
            f"- **Merchant / Business ID:** **`{PAYMENT_CODE}`**\n"
            f"- **Recipient Name to Confirm:** **`{PAYMENT_RECIPIENT}`**\n\n"
            "**Steps:**\n"
            f"1. Dial `{PAYMENT_USSD}` on **Airtel Money** (do **not** pay directly from MTN).\n"
            f"2. Enter Business / Pay Code **`{PAYMENT_CODE}`** and confirm the name **`{PAYMENT_RECIPIENT}`**.\n"
            f"3. Enter amount **`{REGISTRATION_FEE_UGX:,}`**, confirm with your PIN, and note the **{PAYMENT_TRANSACTION_ID_LENGTH}-digit Transaction ID** in your SMS.\n"
            "4. Open **Register / Payment Status -> Check Status / Submit Payment**, look up your email, and enter that 12-digit Transaction ID.\n\n"
            f"Need payment help? WhatsApp **{GUIDANCE_CONTACT_NAME}** at `{_format_ug_display(GUIDANCE_WHATSAPP_NUMBER)}`.",
            None,
        )

    # Registration guide / phone +256 / uppercase / duplicate email
    if _has_any(
        text,
        (
            "register",
            "registering",
            "registration",
            "sign up",
            "signup",
            "registration form",
            "step-by-step",
            "steps",
            "+256",
            "256",
            "uppercase",
            "duplicate",
            "email already",
            "phone number",
        ),
    ):
        return (
            "**Step-by-Step Registration Guide**\n"
            "1. Click **← Back**, open **Register / Payment Status**, and select **New Registration**.\n"
            "2. Enter **Full Name**, **School**, and **Class** (these are automatically saved in uniform **UPPERCASE**).\n"
            f"3. Enter a required Ugandan mobile number — the box starts with **`{DEFAULT_PHONE_PREFIX.strip()}`** (e.g. `+256 706 413 483`).\n"
            "4. Enter a unique **Email Address** (one email per participant) and choose **Kitovu** or **Nagalama**.\n"
            "5. Optionally choose **Makerere University transport**, **Volunteer Interest**, or **Project Showcase**.\n"
            f"6. Submit to get your **Registration ID**, then pay **UGX {REGISTRATION_FEE_UGX:,}** on Airtel Money (`{PAYMENT_USSD}`, ID `{PAYMENT_CODE}`) and submit your **12-digit Transaction ID**.\n\n"
            f"Stuck on a step? Chat with **{GUIDANCE_CONTACT_NAME}** on WhatsApp (`{_format_ug_display(GUIDANCE_WHATSAPP_NUMBER)}`).",
            None,
        )

    # Venues, dates, fees, transport
    if _has_any(
        text,
        (
            "venue",
            "venues",
            "kitovu",
            "nagalama",
            "dates",
            "camp date",
            "camp dates",
            "when is the camp",
            "when is bootcamp",
            "when is the bootcamp",
            "where is the camp",
            "where is bootcamp",
            "where is it",
            "how many days",
            "fee",
            "fees",
            "cost",
            "price",
            "how much is the camp",
            "how much is bootcamp",
            "how much",
            "ugx",
            "transport",
            "makerere",
            "bus",
            "location",
            "locations",
        ),
    ):
        kitovu = CAMP_VENUES["kitovu"]
        nagalama = CAMP_VENUES["nagalama"]
        return (
            f"**Camp Venues, Dates & Fees ({EVENT_NAME})**\n"
            f"- **Camp 1:** {kitovu['name']} — **{kitovu['dates']}** ({kitovu['format']})\n"
            f"- **Camp 2:** {nagalama['name']} — **{nagalama['dates']}** ({nagalama['format']})\n"
            f"- **Registration Fee:** **UGX {REGISTRATION_FEE_UGX:,}** per student (paid via Airtel Money `{PAYMENT_USSD}`, Pay Code `{PAYMENT_CODE}`).\n"
            "- **Transport Option:** Students can request **optional group transport from Makerere University** inside the registration form.\n\n"
            "Both five-day physical camps cover the full STEM curriculum, Code Buddy mentorship, projects, games, and certificates.",
            None,
        )

    # Curriculum, Code Buddy, Games, Projects, Volunteers
    if _has_any(
        text,
        (
            "learn",
            "track",
            "tracks",
            "curriculum",
            "code buddy",
            "game",
            "games",
            "activity",
            "activities",
            "project",
            "projects",
            "volunteer",
            "volunteers",
            "volunteering",
            "skill",
            "skills",
            "coding",
            "programming",
            "robotics",
            "ai",
            "artificial intelligence",
            "certificate",
            "certificates",
        ),
    ):
        tracks = "\n".join(f"- **{item['index']}. {item['title']}:** {item['description']}" for item in PROGRAMME)
        pillars = ", ".join(p["title"] for p in CODE_BUDDY_PILLARS)
        games_count = sum(len(group["items"]) for group in CAMP_ACTIVITIES_GROUPS)
        roles = ", ".join(VOLUNTEER_ROLES)
        return (
            "**STEM Programme, Code Buddy & Camp Activities**\n"
            f"{tracks}\n\n"
            f"- **Code Buddy Model:** {pillars}\n"
            f"- **Games & Open Day:** {games_count}+ outdoor games, relays, team challenges, Camp Fire, and Open Day Project Showcase + Certificate of Participation.\n"
            f"- **Volunteer Roles:** {roles}",
            None,
        )

    # Human support / WhatsApp / phone numbers
    if _has_any(
        text,
        (
            "help",
            "whatsapp",
            "call",
            "support",
            "organizer",
            "organizers",
            "alia",
            "human",
            "talk to someone",
            "contact",
            "contact number",
            "phone",
        ),
    ):
        return (
            "**Camp Support & Direct Guidance**\n"
            f"- **WhatsApp Registration & Payment Guide:** **{GUIDANCE_CONTACT_NAME}** — [`{_format_ug_display(GUIDANCE_WHATSAPP_NUMBER)}`]({GUIDANCE_WHATSAPP_URL})\n"
            f"- **Organizer Phone Lines:** `{_format_ug_display(CONTACT_NUMBER)}` / `{_format_ug_display(SECONDARY_CONTACT_NUMBER)}`\n"
            f"- **Official Verification Email:** `{OFFICIAL_SENDER_EMAIL}`",
            None,
        )

    if _has_any(
        text,
        (
            "hi",
            "hello",
            "hey",
            "good morning",
            "good afternoon",
            "good evening",
            "thanks",
            "thank you",
        ),
    ):
        return (
            "Hello! Happy to help with **STEM Bootcamp 2027**. "
            "Ask me about **venues & dates**, **UGX 150,000 fee**, **Airtel Money `*185*9#` (`6701543`)**, "
            "**step-by-step registration**, or type your **registered email address** to check your live status!",
            None,
        )

    return (
        f"I'm sorry, I am dedicated specifically to **{EVENT_NAME}**, so I don't have information on general or outside topics like that.\n\n"
        "Here is what I can happily help you with:\n"
        "- **Camp venues, dates & fees** (Kitovu & Nagalama, UGX 150,000)\n"
        f"- **Airtel Money payment** (`{PAYMENT_USSD}`, Merchant ID `{PAYMENT_CODE}`)\n"
        "- **Step-by-step registration** (including `+256` phone format)\n"
        "- **Live status & PDF receipt** — just enter your **registered email address** below\n\n"
        f"If you need personal camp assistance, message **{GUIDANCE_CONTACT_NAME}** on WhatsApp at [`{_format_ug_display(GUIDANCE_WHATSAPP_NUMBER)}`]({GUIDANCE_WHATSAPP_URL}).",
        None,
    )
