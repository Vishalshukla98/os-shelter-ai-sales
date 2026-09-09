# OS Shelter AI Sales — Final

## Replace the old project
1. Extract this ZIP into a new folder.
2. Copy your existing `.env` into the extracted project. Do **not** put secrets into the ZIP.
3. Copy your existing `credentials/service-account.json` into `credentials/`.
4. Open PowerShell in the project root.
5. Install dependencies once: `python -m pip install -r requirements.txt`
6. Verify imports/config: `python VERIFY_SETUP.py`
7. Start: `uvicorn backend.main:app --reload --port 8000`
8. Open `http://127.0.0.1:8000/` — use this address, not `0.0.0.0:8000`.

## Test in the UI
- Dashboard → Run controlled discovery
- Discovery → Test 1 search
- Discovery → Discover candidates → Qualify candidates
- Settings → Test Gemini connection
- Settings → Test Google Sheets connection
- Qualified Leads → verify saved leads
- Follow-ups → change status / save follow-up

The project includes compatibility wrappers for older commands that import `backend.google_sheets` or `backend.scorer`; the real implementations remain under `backend/integrations/` and `backend/ai/`.


Frontend build: FINAL-WORKING-v3 (button event delegation + cache bust).
