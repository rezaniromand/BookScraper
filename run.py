"""اجرای برنامه:  python run.py   سپس آدرس http://127.0.0.1:5000 را در مرورگر باز کنید."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
