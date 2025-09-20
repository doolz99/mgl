# ROT.TV

A real-time chat and collaborative drawing app with tag-based pairing, live user counter, home page collage, and profile picture drawing.

## Features
- Home page collage of all sent drawings (live-updating)
- Tag-based user pairing
- Chat UI
- Drawing pad (pen, eraser, clear)
- Collaborative drawing toggle
- Emoticon bank
- Live user counter
- Strict black/white UI, no rounded edges
- Home icon to return to home page
- Profile picture drawing and display in chat

## Running Locally
1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Start the server:
   ```
   uvicorn backend.main:app --reload
   ```
3. Open your browser to [http://localhost:8000](http://localhost:8000)
