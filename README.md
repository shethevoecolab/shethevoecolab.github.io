# Sheth Lab website

Source for https://shethevoecolab.github.io, the website of the Sheth Lab (plant evolutionary ecology, NC State).

👉 **To update the site, see [HOW-TO-UPDATE.md](HOW-TO-UPDATE.md).**

## One-time setup

1. Create a free GitHub **organization** named `shethevoecolab` (github.com → your avatar → *Your organizations* → *New organization* → Free).
2. In that organization, create a **public** repository named exactly `shethevoecolab.github.io`.
3. Upload all files in this folder to it (*Add file → Upload files*, drag the whole folder contents in, *Commit*).
   Make sure the hidden `.github` folder is included. If drag-and-drop skips it, use GitHub Desktop or create
   the files in `.github/` by hand.
4. Repository **Settings → Pages**: Source = *Deploy from a branch*, Branch = `main` / `(root)`.
5. Repository **Settings → Actions → General**: under *Workflow permissions*, choose **Read and write** and tick
   **Allow GitHub Actions to create and approve pull requests**. (Needed for the forms and the weekly publication check.)
6. **Issues → Labels**: create these labels (any color): `site: add news`, `site: add person`,
   `site: add people`, `site: person left`, `site: add photos`.
7. Add lab members who should be able to update the site as collaborators (*Settings → Collaborators*).
   Only collaborators can use the update forms.

The site is live at https://shethevoecolab.github.io a minute or two later.

## How it's built

Plain [Jekyll](https://jekyllrb.com/), built automatically by GitHub Pages (no plugins, nothing to install).

- `_data/*.yml`: all the content (news, people, publications, research, photos)
- `_config.yml`: site settings, menu, and theme
- `_layouts/`, `_includes/`, `*.html`, `*.md`: page templates
- `assets/`: CSS, JavaScript, and images
- `tools/sync_publications.py`: weekly ORCID → Crossref → DataCite publication check
- `tools/apply_issue.py`: turns the GitHub issue forms into edits of `_data/`
- `.github/`: the issue forms and the two automations
