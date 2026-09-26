from flask import Flask
import os

app = Flask(__name__)

@app.route("/")
def home():
    message = os.getenv("APP_MESSAGE", "Hello from Flask!")
    return f"""
    <h1>Docker Homework</h1>
    <p>{message}</p>
    <p>This application is running inside a Docker container.</p>
    """

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)