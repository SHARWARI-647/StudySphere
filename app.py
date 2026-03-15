from flask import Flask, render_template, redirect, url_for
from flask_login import current_user
from dotenv import load_dotenv
import os

# Load .env first
load_dotenv()

from config import config
from routes.auth_routes import auth_bp, login_manager
from routes.doubt_routes import doubts_bp
from routes.notes_routes import notes_bp
from routes.discussion_routes import discussion_bp
from routes.group_routes import groups_bp
from routes.pomodoro_routes import pomodoro_bp
from routes.leaderboard_routes import leaderboard_bp
from routes.matching_routes import matching_bp
from routes.whiteboard_routes import whiteboard_bp
from routes.forum import forum_bp



print("API KEY:", config.GEMINI_API_KEY)   # test if key loads


def create_app():
    app = Flask(__name__)
    app.config.from_object(config)

    # Initialize login manager
    login_manager.init_app(app)

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(doubts_bp, url_prefix="/doubts")
    app.register_blueprint(notes_bp, url_prefix="/notes")
    app.register_blueprint(discussion_bp, url_prefix="/discussions")
    app.register_blueprint(groups_bp, url_prefix="/groups")
    app.register_blueprint(pomodoro_bp, url_prefix="/rooms")
    app.register_blueprint(leaderboard_bp, url_prefix="/leaderboard")
    app.register_blueprint(matching_bp, url_prefix="/matching")
    app.register_blueprint(whiteboard_bp, url_prefix="/whiteboard")
    app.register_blueprint(forum_bp, url_prefix="/forum")
    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("auth.dashboard"))
        return render_template("index.html")

    return app

    @app.route("/check-key")
    def check_key():
        from config import config
        return config.OPENAI_API_KEY or "No key found"

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)