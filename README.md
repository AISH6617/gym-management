# Smart Gym Management System

## Run on Replit (Android phone)
1. Open https://replit.com/ in Chrome and sign in.
2. Create a new Python Repl.
3. Upload/extract this project or create the same files and folders.
4. Install dependencies with `pip install -r requirements.txt`.
5. Run `python app.py`.
6. Open the web preview. Use the preview's public URL on your Android Chrome browser.
7. In Chrome menu, choose **Add to Home screen** to install the PWA.

## Run on a computer
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Visit http://127.0.0.1:5000

## Included in this first working version
- Dashboard counts and payment totals
- Member records
- Trainer records
- Membership plan records
- Payment records
- Workout assignments
- Fitness progress records
- SQLite database created automatically
- Installable PWA shell

## Notes
- This is an educational MVP, not a production-ready system.
- Add authentication, role permissions, CSRF protection, input validation, HTTPS and backups before using real member data.
- The first version stores records locally in `gym.db`.
- Payment entries are manual records; no real payment gateway is connected.
- Membership records can be added through the API in this starter version; a dedicated membership form is a next enhancement.
- Do not enter real sensitive personal or payment data in a public demo.

