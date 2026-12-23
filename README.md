# Oxford University Cortex Club Website

This repository contains the source code and content for the Oxford University Cortex Club website.

The site is hosted using GitHub Pages and is automatically updated whenever changes are merged into the `main` branch.

Live website: https://www.cortexclub.com

---

## Quick start

For routine updates, you usually only need to edit JSON files in:

- `events/`
- `committees/`
- `gallery/`
- `news/`
- `corbrief/` (plus the newsletter PDF in `assets/corbrief/`)

You do **not** need to understand the whole codebase to add an event, update the committee, or post news. Most content changes are JSON edits plus (sometimes) adding an image under `assets/`.

After editing:

1. Preview locally (see below).
2. Commit and merge into `main`.
3. Wait for GitHub Pages to redeploy the live site.

---

## Previewing locally (for IT officers doing updates)

The site loads JSON dynamically, so opening HTML files directly (`file://`) may not work. Use a local server instead.

**Recommended (Python):**

```bash
python3 server.py
```

Then open: [http://localhost:8000](http://localhost:8000)

`server.py` serves the repository root, disables caching, and opens a browser automatically. Press `Ctrl+C` to stop.

**Alternatives:**

```bash
python3 -m http.server 8000
```

Or see `start-server.html` for short instructions (including a Node.js option).

Always preview content changes locally before pushing to `main`.

---

## Website structure

The website is primarily static HTML/CSS/JavaScript, with most recurring content stored as JSON.

Key folders:

- `events/` — event information
- `committees/` — committee member information
- `gallery/` — gallery metadata
- `news/` — news posts
- `corbrief/` — list of CorBrief newsletter issues (the PDFs are in `assets/corbrief/`)
- `sections/` — page sections
- `assets/` — images, logos, policy documents, etc.
- `utils/` — JavaScript used to load and display site content

---

## Updating the animated termcard

The homepage shows the termcard as an animated neuron. It is built automatically from the event files in `events/`. There is no image to update.

**At the start of each term, change one line** at the top of `utils/term-neuron.js`:

```js
week1Sunday: '2026-10-11',  // the Sunday that starts Week 1  <-- update each term
```

Set it to the Sunday that starts Week 1 of the new term. The term label (e.g. `MT26`, `HT27`, `TT27`) is worked out from that date. Then add the term's events as normal (see "Adding a new event").

How it behaves:

- Any event dated from Week 0 to the end of Week 8 appears on the neuron, on the correct week. Several events in the same week share one card.
- Events outside term (e.g. summer socials, Week 9) are left off the neuron. They still appear on the Events page and in the homepage "Latest" section.
- Talks grey out once they have happened. The next upcoming talk is tagged "NEXT".
- After term ends, the neuron stays up with all talks greyed out until `week1Sunday` is changed for the next term.
- If the configured term has no events at all, the section hides itself.
- On phones, the axon runs vertically, with each week lighting up as you scroll.

Files: `utils/term-neuron.js` (behaviour) and `utils/term-neuron.css` (styling). The section itself is near the top of `index.html` (`id="this-term"`).

---

## Homepage "Latest" section

Below the termcard, three cards show the newest item of each kind. They update themselves from the same files as the Events and News pages, so there is nothing to edit here:

- **Events:** the next upcoming event ("Next event"), or the most recent past one between terms ("Latest event").
- **CorBrief:** the issue with the latest `date` in `corbrief/index.json`.
- **News:** the post with the latest `date` in `news/json/`.

Descriptions are cut after four lines. Code: `utils/latest.js`; styles: the `.latest-` rules in `style.css`.

---

## Adding a new event

New events are stored as JSON files in:

`events/`

A template is available at:

`events/template.json`

To add a new event:

1. Copy `events/template.json`.
2. Rename the copied file to something descriptive, for example:

   `JohnSmith.json`

3. Fill in the event information using the same structure as existing event files.
4. Add the new event to:

   `events/index.json`

5. Preview locally, then commit and merge into `main`.

Once the changes are on `main`, GitHub Pages will automatically update the live website.

Existing event files can be used as examples if additional formatting is required.

**Short labels for the animated termcard.** Events also appear on the animated termcard found on the homepage (see previous section). Its cards are small, so it can take condensed information from the `speaker` and `topic` fields. These fields are not mandatory; the code can function without them, but it is advisable to include them. 

```json
{
  "title": "CorTalk: Natural Transposon Variation Shapes Individual Differences in Learning and Memory Dynamics",
  "date": "2026-10-23",
  "description": "Dr Charly Treiber, Associate Professor of Neurogenetics and Behaviour (Department of Biology, University of Oxford). Life and Mind Building, Seminar Room 6, 16:00–17:00.",
  "speaker": "Prof. Charly Treiber (Oxford)",
  "topic": "Genomics, learning and individual behaviour"
}
```

- `title` and `description` are used on the Events page and the homepage "Latest" Events card.
- `speaker` (bold line) and `topic` (small line) are used on the animated termcard. If they are left out, it uses the title and a shortened description instead. `speaker` also appears under the title on the "Latest" Events card, unless it just repeats the title.

**Archive vs delete:** keep past event JSON files even when they are no longer “featured”. Removing a file from `events/index.json` (or leaving past dates in place) hides it from the current listing without losing the data.

---

## Updating the committee

Committee member information is stored in:

`committees/`

Each committee member has an individual JSON file, while:

`committees/index.json`

controls which members are shown on the website. Its `committees` list is the **current** committee (the Committee page's *Current* view). Its `past` section holds earlier committees, one list per academic year (the *Past* view, newest year first):

```json
{
  "committees": ["victor-chan.json", "ben-ibbott.json", "..."],
  "past": {
    "2025-26": ["2025-26/liubou-samson.json", "2025-26/ivan-pekar.json", "..."]
  }
}
```

Each past year has its own folder (e.g. `committees/2025-26/`) holding a **frozen copy** of every member's file as it was that year. Copies are needed because people who serve more than one year change role, course and photo, and the yearly update would otherwise overwrite their earlier details (e.g. Ivan Pekar's 2025–26 file uses `Ivan25-26.jpeg`, his current one `Ivan Pekar_V2.jpg`).

### Yearly handover

1. **Archive the outgoing committee first.** Create a folder named after their year, e.g. `committees/2026-27/`, and copy each outgoing member's JSON file into it unchanged. Members who are leaving can be *moved* there; members who are staying on must be *copied* (their current file is about to change).
2. **Keep their photos.** If a returning member gets a new photo, add it under a new name rather than replacing the old file, so the archived copy still points at their old photo (e.g. `Ivan25-26.jpeg` and `Ivan Pekar_V2.jpg`).
3. In `committees/index.json`, add the year to `past`, listing the copied files with the folder name in front (`"2026-27/name.json"`).
4. **Then update the current committee:** add a JSON file for each new member (use an existing file as a template), put their photo in `assets/committee_photos/`, edit returning members' files, and update the `committees` list.
5. Open a pull request. The automatic check flags a misspelt file name, a missing photo, a year not written like `2026-27`, or a member file that isn't listed anywhere.

Do not delete old member files or photos unless they contain something that must not remain public.

---

## Adding a CorBrief newsletter

Past issues of CorBrief are shown on the News page under the **CorBrief** button (`sections/news.html#corbrief`), grouped by academic year (September to August, newest first), like past events.

To add an issue:

1. **Prepare the PDF.** Print the sent email to PDF from Outlook and tidy it: keep only the sent date at the top (remove the Subject/From/To/Attachments block), and **black out personal email addresses** (club addresses such as `cortex-club@dpag.ox.ac.uk` can stay). Everything in the PDF becomes public and searchable. Aim for 1–2 MB; the check warns above 3 MB and blocks above 10 MB.
2. **Name it** like the others, e.g. `CorBrief_Week_1_HT_2027.pdf` (week, term as MT/HT/TT, year; no spaces, and don't start the name with `_`). Put it in `assets/corbrief/`.
3. **Add an entry** to `corbrief/index.json` (order doesn't matter; the page sorts by date):

```json
{
  "date": "2027-01-19",
  "term": "Hilary",
  "week": 1,
  "summary": "One sentence on what's in it: the CorTalk, highlights, NeuroDigest topic.",
  "file": "CorBrief_Week_1_HT_2027.pdf"
}
```

- `date`: the day it was **sent**, written `YYYY-MM-DD`. It decides the order and which academic year it appears under.
- `term`: `Michaelmas`, `Hilary` or `Trinity`; `week`: a number without quotes (0 for 0th week). The card title is made from these, e.g. "Week 1, Hilary Term 2027".
- For a special issue (e.g. a vacation edition), leave out `term` and `week` and give a `"title"` instead.
- `summary` is optional but helps people find an issue.

Remember the comma between entries (`},` before the next `{`). The automatic check flags a misspelt file name, a badly written date, a week in quotes, an unknown term, a PDF that isn't listed, and oversized PDFs.

Older issues (e.g. from last year) are added the same way; they appear under their own year heading automatically.

---

## Updating the gallery

Gallery metadata is stored in:

`gallery/`

Gallery images currently sit within:

`assets/gallery/`

At the current scale of the website, storing a small number of images directly in the repository is sufficient.

If the gallery expands substantially in future — for example to include:

- photos from society events
- past committee photographs
- speaker photographs
- symposium/event archives

it would be worth moving larger image collections to an external image hosting/CDN service such as **Cloudinary** rather than storing all media directly in the GitHub repository.

This would make it easier to manage large numbers of images and reduce the amount of media stored directly in Git.

---

## Image guidelines

Follow these even while images remain in the repository — they reduce repo size and keep pages fast:

- Avoid uploading raw 10–20 MB phone photos.
- Resize and compress images before committing (aim for roughly under ~500 KB for portraits; under ~1–2 MB for larger gallery photos where possible).
- Prefer JPEG or WebP for photographs; SVG or PNG for logos and graphics with text/transparency.
- Use descriptive filenames (e.g. `Victor Chan.jpg`).
- Where new HTML is written for image-heavy pages, prefer `loading="lazy"` on below-the-fold images.

Good compression can delay the need for Cloudinary or similar for a long time.

---

## Archive vs delete

Default rule: **retain JSON (and photos) even if they are no longer shown.**

| Content | How to hide from the live site | What to keep |
|---------|--------------------------------|--------------|
| Past committee members | Move to the `past` section of `committees/index.json` (see *Yearly handover*) | Keep JSON + photos in the repo |
| Past events | Leave dated files in `events/` (past dates sort to “past”) | Keep JSON files |
| Old news | Leave files in `news/json/` | Keep JSON (and related HTML if any) |
| CorBrief issues | Not needed: all issues stay listed in `corbrief/index.json` as the archive | Keep PDFs |

Only delete files if content is wrong, duplicated, or contains material that must not remain public. Prefer archival retention so future committees can rebuild history pages later.

---

## Policy document

The current policy document is stored at:

`assets/policy/OUCC Policy for Membership, Attendance, and Governance.pdf`

It is linked from the footer of every page ("Membership, Attendance & Governance Policy"). If the file is replaced, keep the same name, or update the footer link on every page (`index.html`, `sections/*.html`, `news/html/*.html`).

The version currently on the website was written alongside the membership scheme introduced during the 2025–26 committee.

Future committees should review whether the membership model and associated policy remain appropriate for the club.

The current committee may:

- retain the existing policy;
- amend it;
- replace it with an earlier policy framework; or
- develop a new policy reflecting the club's current structure.

The intention is simply that the policy should be reviewed as committee structures and membership arrangements evolve.

---

## Automatic checks

Every pull request is checked automatically before you merge it. The result shows near the bottom of the pull request:

- **Green tick:** no problems found, safe to merge.
- **Red cross:** something would break or go missing on the live site. Click **Details** to see which file and what to fix, then fix it on the same branch; the check runs again by itself.
- **Yellow warnings** (inside Details) are worth a look, but don't block merging.

It catches: invalid JSON (missing or extra commas, unescaped quote marks), files listed in an `index.json` that don't exist, files in the wrong folder or without `.json`, missing fields or badly written dates (must be `YYYY-MM-DD`), photos/images/logos that don't exist or whose name starts with `_`, images over 2 MB, newsletter PDFs over 10 MB or missing from `assets/corbrief/`, half-finished links in descriptions, and a `week1Sunday` that isn't a Sunday. It warns about content files that aren't listed in their `index.json` (including newsletter PDFs not in `corbrief/index.json`), images over 500 KB, and PDFs over 3 MB.

The checks live in `.github/scripts/check_site.py` (plain Python, no installs needed). To run them on your own computer: `python3 .github/scripts/check_site.py` from the repository folder.

---

## Search engines (SEO)

These help the site show up in Google for searches like "Cortex Club Oxford". They don't affect how the site looks.

- **Page titles and descriptions:** each page's `<head>` has a `<title>` and a `<meta name="description">`, the text shown in search results. Keep "Cortex Club Oxford" in titles so we aren't confused with other Cortex Clubs.
- **New news article pages:** fill in the description in the copied template, and add the page's address to `sitemap.xml` (one `<url>` line, following the existing ones). Events don't need this; they appear on the Events page.
- **Homepage headline:** edit the wording in `index.html` (`id="hero-title"` and `id="hero-subtitle"`). `utils/typewriter.js` just animates whatever is there.
- **`sitemap.xml` and `robots.txt`** tell search engines which pages exist. Don't delete them.

---

## Deployment

The live website is deployed through GitHub Pages.

Publishing source:

`main` branch → repository root

Changes merged into `main` will automatically trigger a new GitHub Pages deployment.

The custom domain is:

`www.cortexclub.com`

The domain itself is managed through Namecheap.

---

## Recommended workflow

For larger changes:

1. Create a new branch.
2. Make and test changes locally (`python3 server.py`).
3. Open a Pull Request.
4. Review the changes.
5. Merge into `main`.

`main` is protected, so every change goes through a pull request, even small edits on github.com: commit to a new branch, open the pull request, then merge it (no approval needed). Delete the branch after merging.

The `main` branch should always be treated as the live version of the website.

---

## Do not break these things

Avoid casual changes to infrastructure. In particular:

- **Do not delete `CNAME`** — this file maps the site to `www.cortexclub.com`.
- **Do not casually change GitHub Pages settings** (source branch, custom domain, HTTPS) unless you know why.
- **Do not alter Namecheap DNS** unless you understand the records required for the custom domain.
- **Do not rename major folders** (`events/`, `committees/`, `assets/`, `utils/`, `sections/`, `news/`, `gallery/`) without updating all references in HTML/JS.
- **Do not force-push to `main`** or rewrite history on the live branch.

If something about hosting or DNS looks broken, stop and check with someone who has previously managed the domain/GitHub Pages setup.

---

## Access and ownership

The repository is owned by the GitHub organization:

`Oxford-University-Cortex-Club`

Access expectations:

- At least **two** current committee members should retain **Owner** access to the GitHub organization.
- At least **two** people should have access to the **Namecheap** account that manages `cortexclub.com`.
- Prefer the **club email** as the contact/recovery email for GitHub org, domain registrar, and related services, rather than an individual’s personal account.

**Protections:** the ruleset "Protect main (live site)" (repo Settings → Rules → Rulesets) requires pull requests and blocks force pushes and deletion of `main`. The **Claude GitHub app** is installed on this repository (October 2026); remove it in organization Settings → GitHub Apps if no longer needed.

Account credentials for external services (domain registrar, email, analytics, etc.) should be transferred between committees and stored securely. Single-person ownership of critical accounts is a risk — avoid it.

---

## Future suggestions

A few areas future committees may wish to develop further:

### 1. Historical committee archive

Done for committees (the Committee page's *Past* view, from 2025–26). Earlier years could be added if their details can be found (the repository only starts in October 2025).

### 2. Speaker archive

Use the existing event data to turn past speakers into a searchable or browsable archive.

### 3. Expanded media galleries

If event photography becomes a larger part of the site, consider using an external image service such as Cloudinary for scalable image storage and delivery.

### 4. Policy and membership structure

The current governance policy reflects the membership model used during the 2025–26 committee. Future committees should review this periodically and adapt it as appropriate.
