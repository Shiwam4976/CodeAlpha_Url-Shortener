# Simple URL Shortener


python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000/

## API
- POST /shorten `{ "url": "https://example.com" }` → `{ "short_url": "http://127.0.0.1:5000/abc123" }`
- GET /abc123 → redirect to original

## Test
Use form on homepage or curl/Postman.

