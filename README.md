# Oguz Enver Uzan, portfolio

Personal site showing my Kaggle notebooks: https://oguzenveruzan.com/

A GitHub Action runs every day: it reads the public Kaggle profile, adds new notebooks, updates the notebook rank and publishes the site.

- `content.py`: titles, descriptions and search topics
- `stories.py`: the longer text on each project page
- `scripts/share.py`: link preview pictures
- `scripts/motion.py`: the project drawings as GIF files
- `scripts/scenes.py`: animated project drawings
- `scripts/update.py`: fetches notebooks, charts and rank from Kaggle
- `scripts/notify.py`: tells Bing about new and changed pages
- `scripts/build.py`: builds the pages into `_site/`

Run locally:

```
pip install pillow beautifulsoup4
python scripts/build.py
python -m http.server 8123 -d _site
```
