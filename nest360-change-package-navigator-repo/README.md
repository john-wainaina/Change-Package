# NEST360 Change Package Navigator

An interactive web tool for browsing and searching the NEST360 Change Package — linking clinical coverage gaps to tested change ideas across CPAP, KMC, Hypothermia, Phototherapy, and IPC.

**Live tool:** `https://<your-github-username>.github.io/<repository-name>/`

---

## Table of contents

1. [What this repository contains](#1-what-this-repository-contains)
2. [How the tool is updated and deployed](#2-how-the-tool-is-updated-and-deployed; ideally after evert 2-3 months)
3. [Updating the content — the Excel workflow](#3-updating-the-content--the-excel-workflow)
   - [The normal update process](#31-the-normal-update-process)
   - [Multiple resources per change idea](#32-multiple-resources-per-change-idea)
   - [Adding a new resource link](#33-adding-a-new-resource-link)
   - [Updating the version number](#34-updating-the-version-number)
   - [Updating the changelog](#35-updating-the-changelog)
4. [What to do if the build fails](#4-what-to-do-if-the-build-fails)
5. [Embedding the tool elsewhere](#5-embedding-the-tool-elsewhere)
6. [Deep linking to specific gaps](#6-deep-linking-to-specific-gaps)
7. [Repository structure](#7-repository-structure)
8. [For developers: running locally](#8-for-developers-running-locally)

---

## 1. What this repository contains

```
data/
  Change_Package.xlsx   ← THE MASTER FILE — this is what you edit
  _meta.yaml            ← Version number and intro steps (rarely edited)
  resource_links.yaml   ← URL for every clickable resource tag
  additional_resources.yaml

build/
  excel_to_yaml.py      ← Converts the Excel → YAML files automatically
  build.py              ← Converts YAML → final HTML
  template.html         ← HTML/CSS structure
  app.js                ← JavaScript behaviour

.github/workflows/
  deploy.yml            ← GitHub Actions pipeline (runs on every commit)

CHANGELOG.md            ← Version history
README.md               ← This file
```

**The only file the content team needs to edit is `data/Change_Package.xlsx`.**
Everything else is handled automatically.

---

## 2. How the tool is updated and deployed

When you upload a new version of the Excel file and commit:

1. GitHub automatically runs the **Actions pipeline** (about 3 minutes).
2. The pipeline converts the Excel → YAML data files.
3. The YAML files are built into the HTML tool.
4. The new version is **deployed to the live URL**.
5. If anything goes wrong, the previous version stays live.

You do not need to install any software. Everything happens in the browser.

---

## 3. Updating the content — the Excel workflow

### 3.1 The normal update process

The content team maintains `Change_Package.xlsx`. When there are updates — new change ideas, revised rationales, new gaps — the steps are:

1. **Edit the Excel file** as normal. The sheet is called **Template** and has these columns:

   | Intervention | Care Gap | Change Ideas | Rationale | Process Measure | Resource |
   |---|---|---|---|---|---|

2. **Go to the GitHub repository** in a browser.

3. **Navigate to the `data/` folder** and click on `Change_Package.xlsx`.

4. Click the **pencil/edit icon** → then click **Delete file** is not what you want. Instead:
   - Click the **···** menu (three dots) at the top right of the file preview
   - Choose **Replace file** (or go to **Add file → Upload files** and drag the new Excel on top of the old one)

5. Write a clear **commit message**, e.g.: `Update Change Package — April 2026`

6. Click **Commit changes**.

7. Go to the **Actions** tab and watch the pipeline run. A green tick means the site has updated.

That is the complete process. The site updates in about 3 minutes.

---

### 3.2 Multiple resources per change idea

The Resource column supports multiple resources for a single change idea.
Enter them **comma-separated** in the cell:

```
BMET Technical Job Aids, Quality of care tool
```

Up to as many as needed, separated by commas. Do not use line breaks within the cell.

---

### 3.3 Adding a new resource link

If you add a resource name in the Excel that should open a URL when clicked:

1. Go to `data/resource_links.yaml` in the repository.
2. Click **Edit** (pencil icon).
3. Add a line at the end:

```yaml
'Your exact resource name here': 'https://the-url-it-should-open.org'
```

The name must match the Excel cell text **exactly** (same spelling, same capitalisation).

If a resource name has no entry in this file, it will display as plain (non-clickable) text — the tool still works, it just won't be a link.

4. Commit with a message like: `resource_links: add URL for [resource name]`

---

### 3.4 Updating the version number

When releasing a new version of the Change Package:

1. Open `data/_meta.yaml` and click **Edit**.
2. Change the `version` and `release_date` fields:

```yaml
version: "1.1"
release_date: "April 2026"
```

3. Commit: `Bump version to 1.1`
4. Add an entry to `CHANGELOG.md`.

---

### 3.5 Updating the changelog

After each update, open `CHANGELOG.md`, click **Edit**, and add an entry at the top:

```markdown
## [1.1] – April 2026

### CPAP
- Added: 2 new change ideas to "Staff lack knowledge" gap

### IPC
- Updated: revised rationale for hand hygiene idea 3
```

Commit: `CHANGELOG: document v1.1 changes`

---

## 4. What to do if the build fails

1. Go to the **Actions** tab in GitHub.
2. Click the failed run (red ✗).
3. Click the failed step to see the error message.

Common causes:

| Error | Likely cause | Fix |
|---|---|---|
| `Sheet named 'Template' not found` | The Excel sheet was renamed | Rename it back to `Template` |
| `Unrecognised module name` | The Intervention column has a spelling the pipeline doesn't recognise | Check the Intervention column matches exactly: `CPAP`, `KMC`, `Hypothermia`, `Phototherapy`, `Infection Prevention Control (IPC)` |
| `Missing module file` | A YAML file was accidentally deleted | Re-upload the Excel to regenerate it |

The previous working version stays live while the error is being fixed.

---

## 5. Embedding the tool elsewhere

The tool is a single HTML file and works inside an `<iframe>` anywhere.

**R Shiny:**
```r
shiny::tags$iframe(
  src = "https://<username>.github.io/<repo-name>/",
  style = "width:100%; height:85vh; border:none;"
)
```

**Power BI / Tableau:** Use the "Web content" or "Web page" visual with the GitHub Pages URL.

**NEST360 website:**
```html
<iframe src="https://<username>.github.io/<repo-name>/"
        style="width:100%; height:800px; border:none;"
        title="Change Package Navigator">
</iframe>
```

---

## 6. Deep linking to specific gaps

Every module and gap has a permanent URL for linking from dashboards.

**Module:** `https://<pages-url>/#/<module-id>`
**Gap:** `https://<pages-url>/#/<module-id>/<gap-id>`

Examples:

| Link target | URL |
|---|---|
| CPAP module | `#/cpap` |
| CPAP — Staff knowledge gap | `#/cpap/knowledge` |
| IPC — Hand hygiene gap | `#/ipc/hand-hygiene` |
| KMC — Mothers unavailable | `#/kmc/mothers-unavailable` |
| Hypothermia — Transport | `#/hypothermia/transport` |

The **Copy link** button on any module or gap page gives you the exact URL.

---

## 7. Repository structure

```
.
├── .github/workflows/deploy.yml   GitHub Actions pipeline
├── .gitlab-ci.yml                 GitLab CI pipeline (if using GitLab)
├── CHANGELOG.md
├── README.md
├── data/
│   ├── Change_Package.xlsx        ← THE MASTER — edit this
│   ├── _meta.yaml                 Version and intro steps
│   ├── resource_links.yaml        Resource name → URL mapping
│   ├── additional_resources.yaml
│   ├── cpap.yaml                  Auto-generated from Excel
│   ├── kmc.yaml                   Auto-generated from Excel
│   ├── hypothermia.yaml           Auto-generated from Excel
│   ├── phototherapy.yaml          Auto-generated from Excel
│   └── ipc.yaml                   Auto-generated from Excel
├── build/
│   ├── excel_to_yaml.py           Excel → YAML converter
│   ├── build.py                   YAML → HTML builder
│   ├── template.html
│   └── app.js
└── dist/                          Auto-generated, do not edit
    └── nest360-change-package-navigator.html
```

---

## 8. For developers: running locally

Requirements: Python 3.8+, PyYAML, openpyxl

```bash
git clone https://github.com/<username>/<repo-name>.git
cd <repo-name>

pip install pyyaml openpyxl

# Convert Excel to YAML
python3 build/excel_to_yaml.py

# Build HTML
python3 build/build.py

# Open in browser
open dist/nest360-change-package-navigator.html
```

**Do not commit the `dist/` folder** — it is auto-generated by the pipeline.
