# PostMaker Desktop App

This is a Python desktop chat app built with `PySide6` and styled using `qt-material` for a Material-inspired interface.

## Features

- OpenAI API key input
- Prompt input area
- Chat transcript panel
- `Start Processing` button
- LinkedIn post workflow powered by `postAgent.py`

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

## Next Step

The `Start Processing` button now initializes the OpenAI client from the entered API key, runs the workflow in `postAgent.py`, and shows the final generated response in the desktop chat.
