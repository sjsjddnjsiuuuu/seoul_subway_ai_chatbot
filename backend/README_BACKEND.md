# Backend 실행

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env
# .env에 키 입력 후
uvicorn app.main:app --reload --port 8000
```
