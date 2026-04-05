from flask import Flask, render_template

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-key-123' # Required for sessions later

@app.route('/')
def index():
    return "<h1>Finance Dashboard Backend is Running</h1>"

if __name__ == '__main__':
    app.run(debug=True)