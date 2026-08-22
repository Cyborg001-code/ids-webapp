from app import create_app, db
from app.models import Flow, Alert, Config

def init_db():
    app = create_app()
    with app.app_context():
        db.create_all()
        # Insert default config if not exists
        if Config.query.first() is None:
            default_config = Config()
            db.session.add(default_config)
            db.session.commit()
            print("✅ Default configuration inserted.")
        print("✅ Database tables created.")

if __name__ == "__main__":
    init_db()