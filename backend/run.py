from app import create_app
from app.scheduler import start_expiry_scheduler

app = create_app()
start_expiry_scheduler(app)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
