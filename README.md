# STEM Academy – STEM Bootcamp 2027

A Streamlit registration portal for the two January 2027 STEM Bootcamp venues.
The project uses the reusable Streamlit, validation, and Google Sheets patterns
from CODE-BUDDY, but has its own code, schema, credentials, and spreadsheet setting.

## Run locally

1. Create a virtual environment and install dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Copy `.streamlit\secrets.toml.example` to `.streamlit\secrets.toml`.
3. Configure a **separate CAMP Google spreadsheet** and service account with
   access to that spreadsheet. Add a strong `admin_password`.
4. Start the portal:

   ```powershell
   streamlit run app.py
   ```

5. Open the protected admin route with `?admin=1` appended to the app URL.
   The route also requires the configured admin password.

## Configuration still required

- Confirmed venue-specific fees: add `[fees]` with `kitovu` and `nagalama`
  amounts to secrets. Until then, the portal displays that fees are unconfirmed.
- Official payment instructions/method and transport arrangements.
- Approved STEM Academy logo and licensed photos. The current design does not
  claim that generic stock photos depict past STEM Academy events.

The payment code and recipient are shown as supplied. A registration is not
payment confirmation; references remain **Pending Verification** until an
authorized administrator checks them and records a decision.

## Illustrative imagery

The site uses two African classroom/computer-lab images from Wikimedia Commons.
They are CC0 and are explicitly labeled as illustrative, not as photos from
past STEM Academy events:

- [Students using a computer laptop (Ghana)](https://commons.wikimedia.org/wiki/File:Students_using_a_computer_laptop.jpg)
- [Nala Secondary School students at computer lab (Tanzania)](https://commons.wikimedia.org/wiki/File:Nala_Secondary_School_Students_at_computer_Lab.jpg)

## Data separation

This application requires a dedicated `spreadsheet.sheet_id`. It does not
read or write CODE-BUDDY's data. Do not configure CODE-BUDDY's spreadsheet ID
or service-account secrets here. Never commit `.streamlit/secrets.toml` or
service-account credentials.
