from flask import Flask
from flask_cors import CORS
from models import db
import os
from dotenv import load_dotenv

load_dotenv()

def create_app():
    app = Flask(__name__)
    CORS(app)
    
    # Configure SQLite database
    basedir = os.path.abspath(os.path.dirname(__name__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'loadbalancer.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Secret Key for JWT
    app.config['SECRET_KEY'] = 'super-secret-key-change-in-prod'
    
    db.init_app(app)
    
    with app.app_context():
        # Import models here to ensure they are registered
        from models import User, Subject, StudySession
        db.create_all()
        
    # Register blueprints
    from routes.auth import auth_bp
    from routes.subjects import subjects_bp
    from routes.schedule import schedule_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(subjects_bp, url_prefix='/api/subjects')
    app.register_blueprint(schedule_bp, url_prefix='/api/schedule')

    @app.route('/health')
    def health():
        return {'status': 'healthy'}
        
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
