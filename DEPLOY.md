# Deploying Farm-to-Market Platform

To make your application accessible to everyone with a stable, permanent link, we recommend deploying it to **Render.com**. It is free, easy, and supports the technology stack we used (Python/Flask).

## 1. Get Your Code Ready
1. Ensure `Procfile`, `requirements.txt`, and `runtime.txt` are in your project folder (I have already created these for you).
2. You will need a GitHub account. If you don't have one, create one at [github.com](https://github.com).

## 2. Push Code to GitHub
Open a terminal in your project folder and run:
```bash
git init
git add .
git commit -m "Initial commit"
# Create a new repository on GitHub website, then run the command they show you, e.g.:
# git remote add origin https://github.com/YOUR_USERNAME/farm-market.git
git push -u origin master
```

## 3. Deploy on Render (Free)
1. Go to [dashboard.render.com](https://dashboard.render.com) and sign up/login.
2. Click **"New +"** and select **"Web Service"**.
3. Connect your GitHub account and select the `farm-market` repository you just pushed.
4. Render will automatically detect the configuration:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt` (Make sure this is set)
   - **Start Command:** `gunicorn app:app` (This should be auto-detected from Procfile)
5. select the **"Free"** plan.
6. Click **"Create Web Service"**.

## 4. That's it!
Render will take a few minutes to build your site. Once done, it will give you a persistent URL like:
`https://farm-market.onrender.com`

This URL is:
- **Permanent** (won't change effectively).
- **Secure** (HTTPS enabled automatically).
- **Public** (accessible on mobile and Chrome).

## Real-Time Features
I have updated the code to include **HTMX** for real-time updates. The Dashboard feeds will now automatically refresh every 10 seconds to show new listings and demands without reloading the page.
