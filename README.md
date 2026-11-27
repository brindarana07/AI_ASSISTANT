AI ASSISTANT

AI ASSISTANT is a calm, focused AI workspace built with React and Flask. It helps users ask questions, summarize long content, create original writing, and get study guidance using Google Gemini or Groq.

The app is designed to feel simple and thoughtful, with a clean interface that keeps the experience comfortable and distraction-free. The backend supports Gemini by default and can also be configured to use Groq.

## Configure the AI provider

Set these values in `backend/.env` to use Groq, then restart the backend:

```env
AI_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
FLASK_DEBUG=false
```

Put these settings in `backend/.env`. Use the model ID shown in your Groq account if that model is not enabled for you. The Groq key must be assigned to `GROQ_API_KEY`; `GEMINI_API_KEY` is only used when `AI_PROVIDER=gemini`. Keep `FLASK_DEBUG=false` when testing a real provider, and restart the backend after editing `.env`. Do not commit `.env` or share your API key.

## Gemini API troubleshooting

The Gemini API can return `503 UNAVAILABLE` when the selected model is temporarily experiencing high demand. The backend now returns HTTP 503 with a retry message in this case; wait briefly and submit the request again. Repeated failures may be resolved by setting `GEMINI_MODEL` in `backend/.env` to another model currently available to your Google AI Studio project, then restarting the backend. The default is `gemini-flash-latest`.

This is different from authentication errors (`401`/`403`) or rate limits (`429`), which require checking the API key or waiting for the quota window to reset.

## Features

- Ask questions and get clear, direct answers
- Summarize articles, notes, or long text into concise ideas
- Generate creative content such as stories, poems, or sci-fi prompts
- Get study support with structured guidance and planning
- Choose from multiple response styles for each task
- Copy responses with one click
- Leave lightweight feedback after each answer
- Built with a simple local-first setup for easy development


## Tech Stack

### Frontend
- React
- Vite
- Axios
- Tailwind CSS 


### Backend
- Python
- Flask
- Flask-CORS
- Google GenAI SDK and Groq API
- SQLite
- python-dotenv

## Project Structure


AI-ASSISTANT/
├── backend/
│   ├── app.py
│   ├── routes.py
│   ├── gemini_service.py
│   ├── prompt_manager.py
│   ├── feedback.py
│   ├── database.py
│   ├── config.py
│   ├── requirements.txt
│   ├── .env.example
│   └── start_backend.bat
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── package.json
│   ├── index.html
│   └── vite.config.js
├── README.md
├── .gitignore

