# Recipe Recommender
<<<<<<< HEAD


=======
Project for CS322 - Intro to Software Engineering
>>>>>>> 7108f99ec15c99b155b9617a659104a985c30228

Type the ingredients you have, get nine AI-suggested recipes, and save your favorites with notes.

![recommendations](screenshots/recommendations.png)
![favorites](screenshots/favorites.png)


## Tech stack
- Docker + Docker Compose (two containers: Flask app and MongoDB)
- Flask 3.1.3, pymongo 4.20.2, requests 2.34.2, Python 3.15.2
- MongoDB 7 (`mongo:7` image)
- Frontend: vanilla JavaScript (fetch/AJAX), jQuery 3.7.1; Inter font from Google Fonts
- AI: Google Gemini API (`gemini-3.5-flash-lite`)

## How to run
1. Copy `credentials.ini.example` to `credentials.ini` and paste in a Gemini API key (https://aistudio.google.com/apikey), without the key the app will start but suggestions won't work.
2. `docker compose up --build`
3. Open http://localhost:5001 (Flask runs on 5000 inside the container, mapped to 5001; Mongo on 27017 internally)



## REST API

| Method | Path | What it does |
|---|---|---|
| POST | `/api/recipes` | Send `{"items": [...]}`, get AI-suggested recipes back |
| GET | `/api/favorites` | List saved recipes |
| POST | `/api/favorites` | Save a recipe |
| PUT | `/api/favorites/<id>` | Update the note on a favorite |
| DELETE | `/api/favorites/<id>` | Delete a favorite |

## Questions
**What is cool about this project?**

This is a simple but really useful project. Most recipe sites start with a recipe and make you hunt for ingredients. This one goes the other way around, so you can use what's already in your kitchen instead of shopping for a recipe. You can also save recipes that you like and add notes to them. 

**What AI tools did I use, and for what?**

Claude: Code generation and debugging. Model: Sonnet 5.5
Gemini API: Used inside the app for text generation in the form of a recipe. Model: gemini-3.5-flash-lite. 
    Prompt:  
        f"Suggest {NUM_RECIPES} simple recipes that use mostly these ingredients: " + ", ".join(ingredients) + ". "
        "Ignore anything that is not a real food ingredient. If none of it is food, reply with an empty list []. "
        "Reply with ONLY a JSON list. Each item must look like "
        '{"title": "...", "ingredients": ["..."], "steps": ["..."]}.'

**What did I learn?**

 Since I do not have control over what the user enters I have to prompt the AI to first check if the inputs are valid ingredients. I also have to validate the output of the AI to make sure the data is formatted the way I want, so things don't go wrong when trying to manipulate the data. 

 I also learned that sometimes simple UI/UX is better. I originally wanted to make the UX more fun and interactive, but when I was thinking about what I don't like about most recipe sites I realized that they are overwhelming and have too much going on, which doesn't help with the stress of cooking. So I decided to keep the UI/UX as simple as possible by having the user just do one thing, and use colors that are calming and easy to look at. 

**Main technical challenges and how I solved them**

I clicked Submit and nothing showed up. I learned that because the button was inside a `<form>`, the browser submitted the form and reloaded the page before my AJAX request could finish. I fixed it by handling the form's submit event and calling event.preventDefault() so the page stays put.

Find recipes gave a 502 error in the console, and nothing showed up on the page. I looked at the docker logs and found that the request had timed out after 30 seconds. This happened because the default model gemini-3.5-flash was too slow to answer inside the 30 second limit. I fixed it by listing models that could be used with my key, then picking gemini-3.5-flash-lite which answers much faster. 
