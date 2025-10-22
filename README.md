# Crime Report Management System (Flask + SQLite)
## Setup
1. Create a virtual environment (recommended):
 ```bash
python -m venv venv
source venv/bin/activate # on Windows: venv\Scripts\activate
 ```
2. Install requirements:
 ```bash
pip install -r requirements.txt
 ```
3. Run the app:
 ```bash
python app.py
 ```
4. Open your browser at `http://127.0.0.1:5000`
Optional: create an admin by running `python utils/init_admin.py` after the DB
is created. Default admin credentials in the script: `admin@example.com` /
`adminpass` (change these!).
## Notes
- Uploaded images are stored in `static/uploads`.
- Change `app.secret_key` to a strong value before deploying.
- For production, disable `debug` and use a proper WSGI server.
