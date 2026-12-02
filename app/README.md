# App source goes here

Copy these files from https://github.com/shivangknows/password-recovery-tool into this folder (next to `Dockerfile`):

- `streamlit_app.py`
- `password_recovery.py`
- `wordlist.txt`
- `requirements.txt`
- (optionally) `create_test_files.py`

Then from the repo root:

```bash
docker build -t password-recovery-app ./app
docker run -p 8501:8501 password-recovery-app
```

Visit `http://localhost:8501` to confirm it works before Jenkins ever touches it.
