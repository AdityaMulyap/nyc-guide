# Holiday guide template

One static page: a guide to a place for a set of days, with a daily board, a map, Google Maps stars and opening hours.

## Files

- `index.html`: the page. It never changes between trips.
- `data.js`: everything the page shows. Built by `build.py`.
- `guide.json`: title, dates, day labels, section order, top notes, and the starting board.
- `research/*.json`: the sections. Each file is `{"flags": [...], "sections": [{"id", "title", "intro", "items": [...]}]}`.
- `maps.json`: Google Maps stars, review count, coordinates and weekly hours, keyed by each item's `maps_query`.

An item can have: `name`, `kind`, `status`, `venue`, `area`, `address`, `hours` (one value per day key), `price`, `deal`, `when`, `review`, `note`, `url`, `maps_query`, `verified`.

## A guide for another place

1. Copy this folder.
2. Edit `guide.json` (title, dates, `days`, `dayKeys`, `order`).
3. Replace the files in `research/` and delete `maps.json`.
4. Run `python3 build.py`, then open `index.html`.

`python3 serve.py` gives a local preview. `python3 build.py --queries` lists the places that still have no Google Maps data.
