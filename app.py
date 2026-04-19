from flask import Flask, request, redirect, render_template, jsonify, abort
import sqlite3
import os
import time
import re
from urllib.parse import urlparse

app = Flask(__name__)

# Base62 chars for short codes
BASE62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def base62_encode(num):
    if num == 0:
        return BASE62[0]
    s = ''
    while num > 0:
        s = BASE62[num % 62] + s
        num //= 62
    return s

def init_db():
    if not os.path.exists('instance'):
        os.makedirs('instance')
    conn = sqlite3.connect('instance/database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS urls
                 (short_code TEXT PRIMARY KEY, long_url TEXT UNIQUE, created_at INTEGER, clicks INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

def is_valid_url(url):
    regex = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return regex.match(url) is not None

@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')

@app.route('/shorten', methods=['POST'])
def shorten():
    data = request.get_json()
    long_url = data.get('url', '').strip()
    
    if not long_url:
        return jsonify({'error': 'URL required'}), 400
    
    if not is_valid_url(long_url):
        return jsonify({'error': 'Invalid URL'}), 400
    
    conn = sqlite3.connect('instance/database.db')
    c = conn.cursor()
    
    # Use timestamp as base for unique id
    timestamp = int(time.time() * 1000)
    short_code = base62_encode(timestamp)
    
    # Ensure unique by appending counter if needed
    counter = 1
    while True:
        try:
            c.execute("INSERT INTO urls (short_code, long_url, created_at) VALUES (?, ?, ?)",
                      (short_code, long_url, int(time.time())))
            conn.commit()
            break
        except sqlite3.IntegrityError:
            short_code = base62_encode(timestamp + counter)
            counter += 1
    
    conn.close()
    
    short_url = f"http://127.0.0.1:5000/{short_code}"
    return jsonify({'short_url': short_url, 'short_code': short_code})

@app.route('/<short_code>')
def redirect_url(short_code):
    conn = sqlite3.connect('instance/database.db')
    c = conn.cursor()
    c.execute("SELECT long_url, clicks FROM urls WHERE short_code = ?", (short_code,))
    result = c.fetchone()
    conn.close()
    
    if not result:
        abort(404)
    
    long_url, clicks = result
    # Update clicks
    conn = sqlite3.connect('instance/database.db')
    c = conn.cursor()
    c.execute("UPDATE urls SET clicks = ? WHERE short_code = ?", (clicks + 1, short_code))
    conn.commit()
    conn.close()
    
    return redirect(long_url)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='127.0.0.1', port=5000)
