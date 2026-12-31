from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.engine import make_url
from dotenv import load_dotenv
import os
import ssl

load_dotenv()
app = Flask(__name__)
CORS(app)

# pg8000 is a PostgreSQL driver written in plain Python. It takes its
# security settings here instead of from the end of the Neon address.
url = make_url(os.environ["DATABASE_URL"])
app.config["SQLALCHEMY_DATABASE_URI"] = url.set(
    drivername="postgresql+pg8000", query={}
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True,  # Neon closes idle connections, so check each one first
    "connect_args": {"ssl_context": ssl.create_default_context()},
}

db = SQLAlchemy(app)

import routes as routes
