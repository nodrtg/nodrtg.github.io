# NBA relative ratings

Relative offensive and defensive ratings for every NBA team season since 1996-97, from [PBP Stats](https://www.pbpstats.com).

`site/` is the website. `update.py` refreshes `site/data` from PBP Stats and changes nothing if a check fails. The workflow in `.github/workflows` runs it every day at 2:57 am Pacific and redeploys the site.
