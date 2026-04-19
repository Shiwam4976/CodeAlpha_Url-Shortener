const express = require('express');
const sqlite3 = require('sqlite3').verbose();
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = 3000;
const DB_PATH = path.join(__dirname, 'instance', 'database.db');

// Middleware
app.use(express.json());
app.use(express.static('static'));

// Base62 chars
const BASE62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

function base62_encode(num) {
  if (num === 0) return BASE62[0];
  let s = '';
  while (num > 0) {
    s = BASE62[num % 62] + s;
    num = Math.floor(num / 62);
  }
  return s;
}

function init_db() {
  const dbDir = path.dirname(DB_PATH);
  if (!fs.existsSync(dbDir)) {
    fs.mkdirSync(dbDir, { recursive: true });
  }
  const db = new sqlite3.Database(DB_PATH);
  db.run(`CREATE TABLE IF NOT EXISTS urls (
    short_code TEXT PRIMARY KEY,
    long_url TEXT UNIQUE,
    created_at INTEGER,
    clicks INTEGER DEFAULT 0
  )`, (err) => {
    if (err) console.error('DB init error:', err);
    db.close();
  });
}

function is_valid_url(url) {
  // Simplified URL validation
  try {
    new URL(url);
    return url.startsWith('http://') || url.startsWith('https://');
  } catch {
    return false;
  }
}

// Routes
app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, 'templates', 'index.html'));
});

app.post('/shorten', (req, res) => {
  const long_url = (req.body.url || '').trim();
  if (!long_url) {
    return res.status(400).json({ error: 'URL required' });
  }
  if (!is_valid_url(long_url)) {
    return res.status(400).json({ error: 'Invalid URL' });
  }

  const db = new sqlite3.Database(DB_PATH);

  const timestamp = Date.now();
  let short_code = base62_encode(timestamp);
  let counter = 1;

  const tryInsert = () => {
    db.run("INSERT INTO urls (short_code, long_url, created_at) VALUES (?, ?, ?)",
      [short_code, long_url, Math.floor(Date.now() / 1000)],
      function(err) {
        if (err) {
          if (err.message.includes('SQLITE_CONSTRAINT')) {
            short_code = base62_encode(timestamp + counter);
            counter++;
            tryInsert();
            return;
          }
          db.close();
          return res.status(500).json({ error: 'Database error' });
        }
        const short_url = `http://localhost:${PORT}/${short_code}`;
        db.close();
        res.json({ short_url, short_code });
      }
    );
  };
  tryInsert();
});

app.get('/:short_code', (req, res) => {
  const { short_code } = req.params;
  const db = new sqlite3.Database(DB_PATH);
  db.get("SELECT long_url, clicks FROM urls WHERE short_code = ?", [short_code], (err, row) => {
    if (err || !row) {
      db.close();
      return res.status(404).send('Short URL not found');
    }
    db.run("UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?", [short_code]);
    db.close();
    res.redirect(row.long_url);
  });
});

init_db();

app.listen(PORT, '127.0.0.1', () => {
  console.log(`🚀 Server running at http://localhost:${PORT}`);
});
