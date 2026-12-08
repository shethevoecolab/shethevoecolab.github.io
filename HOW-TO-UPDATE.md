# How to update the Sheth Lab website

The site lives at **https://shethevoecolab.github.io**. Everything is edited on
github.com. You never need to install anything. Changes go live about a minute after you save.

There are two ways to update it:

- **Easy forms** (recommended): go to the repository → **Issues** → **New issue** and pick a form.
- **Edit the data files directly**: open a file in the `_data` folder, click the ✏️ pencil, edit, and click **Commit changes**.

---

## 📰 News

**Form:** *Issues → New issue → "Add news"*. Type the season (e.g. `Fall 2026`) and your items, one per line.
If the season already exists, the items go at the top of it; otherwise a new season is started.

**Or edit** `_data/news.yml`. The newest season goes at the top:

```yaml
- season: Fall 2026
  items:
    - "Kaleb defended his dissertation! Congratulations, Dr. Goff!"
    - "Annabel received a [Graduate Research Fellowship](https://www.nsfgrfp.org/)."
```

**Archive is automatic.** The home page shows the 2 newest seasons. The News page shows the
3 newest in full and folds all older ones into an "Archive" section. To change those numbers,
edit `home_news_seasons` and `news_open_seasons` in `_config.yml`.

---

## 🌱 People

Everyone is in one list in `_data/people.yml`. A person is **current** until you give them an
`end:` year. Then they move to **Former lab members** automatically.

| To do this | Use this form | Or in `_data/people.yml` |
|---|---|---|
| Add one person | "Add a lab member" (attach their photo) | Copy an entry and edit it |
| Add many people | "Add several lab members" (paste the list and drag in all the photos, each named after the person, e.g. `Jane_Doe.jpg`) | Copy several entries |
| Someone leaves | "Move someone to Former lab members" | Add `end: 2026` and (optional) `now: "Ph.D. student, X Lab, Y University"` |

A person entry looks like this:

```yaml
  - name: Jane Doe
    role: Undergraduate Researcher
    start: 2026
    photo: jane-doe.jpg          # file in assets/img/people/ (optional, initials show if missing)
    email: jdoe@ncsu.edu         # optional
    bio: >-
      Jane is a plant biology major who loves *Mimulus*.
```

**Photos:** upload to `assets/img/people/` (Add file → Upload files). Square-ish headshots work best.
The forms resize photos for you; if you upload by hand, keep them under ~1 MB.

---

## 📄 Publications

**New papers are added automatically.** Every Monday, the site checks Seema's ORCID record
(0000-0001-8284-7608) for papers that aren't on the site yet. For each new paper it:

- fills in authors, title, journal, volume, and pages from Crossref,
- puts current and former lab members in **bold**,
- adds **Data** and **Code** buttons when it finds the paper's Dryad / Zenodo / Figshare records,
- removes the preprint when the published version appears,
- adds missing Data/Code buttons to papers that are already listed.

It then opens a **Pull request** called "New publications found". Open it, check the details,
and click **Merge**. (To run the check right away: Actions tab → "Check for new publications" → Run workflow.)

*Why ORCID instead of Google Scholar?* Scholar has no official way for other programs to read
it and blocks automated access, so a Scholar-based sync would break often. ORCID lists the same papers and
updates itself through Crossref and NC State Libraries. To make sure that keeps happening: in ORCID →
*Works* → *Add* → *Search & link*, authorize **Crossref Metadata Search** and set up **auto-update**.

**By hand:** `_data/publications.yml`. Copy an entry; put lab members in `**bold**` and
species in `*italics*`. To stop the robot from adding something (e.g. a correction), add its DOI under
`ignore_dois:` at the bottom of that file.

---

## 🖼️ Photos page and Research-page slideshow

**Easiest:** **Issues → New issue → 📷 Add photos**.
1. Drag your photos into the box (straight from your phone or computer, any size).
2. On the line under each photo, type its caption. Put species names in `*asterisks*` for italics.
3. Choose where they go: the **Photos page**, the **slideshow** (top of the Research page), or both.
4. For the Photos page, pick a section and (optionally) a year.
5. Press **Submit new issue**. The photos are resized and added within a couple of minutes.

New photos go to the top of their section and to the front of the slideshow.

**To remove or reorder photos:** open `_data/photos.yml` (Photos page) or `_data/slideshow.yml`
(slideshow), click the pencil ✏️, and delete or move the two or three lines for that photo.
To put an existing Photos-page picture in the slideshow, copy its `file:` name into
`_data/slideshow.yml` with `photos/` in front (e.g. `- file: photos/2025-spring.jpg`) and a `caption:` line under it.
If the slideshow crops off the important part of a photo, add a line such as
`position: center 80%` under it (0% keeps the top in view, 100% the bottom).

**Home-page background photo:** replace `assets/img/home-background.jpg` with another wide photo
(same file name).

## 🔬 Research

Edit `_data/research.yml`. Each project has a short title (used in the jump links), an image in
`assets/img/research/`, the full description, and related papers. Add `image_size: large`
(20% bigger) or `image_size: small` (15% smaller) to resize a project's picture.

## 🎨 Change the look

In `_config.yml`:
- `theme:` colours: `field-guide`, `scarlet`, `herbarium`, `alpine`, `desert-bloom`
- `layout_style:` `classic`, `split`, `banner`
- `research_style:` `magazine`, `zigzag`, `sidebar`
- `font_pair:` `fraunces`, `playfair`, `merriweather`, `dm`, `nunito`
- `slideshow_seconds:` how long each home-page photo shows

**Logo:** to show the lab logo instead of the text wordmark, upload it as
`assets/img/sheth-lab-logo.png`. It appears automatically.

---

## Formatting cheat sheet

| You type | You get |
|---|---|
| `*Mimulus cardinalis*` | *Mimulus cardinalis* |
| `**SN Sheth**` | **SN Sheth** |
| `[link text](https://example.com)` | a link |

If a line contains a colon or starts with `*`, wrap it in "double quotes".
If you break something, GitHub emails you, and the old version stays live until it's fixed.
Every change is saved in the history, so you can always undo it.
