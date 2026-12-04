# STEM Academy – STEM Bootcamp 2027

A streamlined Streamlit registration portal for the two January 2027 STEM Bootcamp venues.
The project uses the reusable Streamlit, validation, and Google Sheets patterns
from CODE-BUDDY, but has its own code, schema, credentials, and spreadsheet setting.

The public site follows the supplied STEM Academy reference across two streamlined pages:
**Showcase** (hero flyer, venues, What Students Will Learn, Code Buddy mentorship,
20+ camp activities, and contact/payment details) and **Register / Payment Status**.
New participants register once and receive a Registration ID. Returning
participants can retrieve their registration using their registered email,
then submit payment details or view their status. Both venues have the same
UGX 150,000 registration fee.

## Run locally

1. Create a virtual environment and install dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Copy `.streamlit\secrets.toml.example` to `.streamlit\secrets.toml`.
3. Configure a **separate CAMP Google spreadsheet** and service account with
   access to that spreadsheet. Add one or more strong passwords under `admin_passwords`.
4. Start the portal:

   ```powershell
   streamlit run app.py
   ```

5. Open the protected admin route with `?admin=1` appended to the app URL.
   The route also requires the configured admin password.

## Organizer configuration

- The official payment method and any additional payment instructions.
- Transport arrangements.
- Approved STEM Academy logo, if it should replace the logo/artwork in the
  supplied promotional images.

The payment code and recipient are shown as supplied. Payment references remain
**Pending Verification** until an authorized administrator checks them and
records a decision. A payment reference is never confirmed automatically.

### Automatic verification emails (Gmail App Password)

Add an `[email]` section to Streamlit Secrets with `sender_email` and a
16-character Google `app_password` (from Google Account -> Security -> 2-Step
Verification -> App passwords). When an admin marks a payment **Confirmed** or
**Rejected**, the portal automatically emails the participant (attaching a
confirmation receipt PDF on approval).

## Event images

The Home hero uses the supplied STEM Bootcamp event poster from
`assets/images/`. The public pages use responsive text and cards for the
programme and camp activities; they do not imply that promotional artwork
shows photographs from a previous camp.

## Data separation

This application requires a dedicated `spreadsheet.sheet_id`. It does not
read or write CODE-BUDDY's data. Do not configure CODE-BUDDY's spreadsheet ID
or service-account secrets here. Never commit `.streamlit/secrets.toml` or
service-account credentials.
