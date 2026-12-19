# BoardRankBD By Ashraf's Knowledge !!!

![Brand](https://img.shields.io/badge/Brand-Ashraf%27s_Knowledge_%21%21%21-059669?style=for-the-badge)
![Hosting](https://img.shields.io/badge/GitHub_Pages-Free-0f766e?style=for-the-badge)
![Automation](https://img.shields.io/badge/Auto--Update-GitHub_Actions-2563eb?style=for-the-badge)
![Coverage](https://img.shields.io/badge/Boards-All_BD_%2B_BTEB-d97706?style=for-the-badge)

An automated, GitHub Pages-ready unofficial result ranking & Omni-Search portal by **Ashraf's Knowledge !!!** for **all Bangladesh General Education Boards (SSC / HSC)** and **BTEB Diploma / Technical** results.

---

## Features
- **Omni-Search:** Instantly search by Roll, Registration Number, Student Name, Father's / Mother's Name, School / Polytechnic Institute, EIIN, Board, Group/Technology, or Semester.
- **All Boards + BTEB Diploma:** Separate & combined modes covering General Boards (SSC/HSC) and BTEB Diploma (with referred subject tracking & regulation tags).
- **Top 100 Institutes Leaderboard:** Dynamic ranking by pass rate, top scorers (GPA 5.00 / CGPA 4.00), and average GPA.
- **GPA & CGPA Calculators:** Built-in SSC/HSC GPA calculator (4th subject logic) and editable-weight BTEB Probidhan CGPA calculator (2016 / 2022 presets).
- **Favorites, Print/PDF Card & Privacy Blur Toggle:** Save favorite records locally, print clean unofficial result cards, export filtered results to CSV, and optionally blur sensitive fields.
- **100% Free Auto-Update Pipeline:** GitHub Actions runs every 6 hours to check `bteb.gov.bd` for newly posted public PDF attachments and automatically parses anything dropped into `inbox/`.

---

## Folder Structure
```text
├── index.html                        # Full responsive UI (auto-loads data/manifest.json)
├── inbox/                            # Drop public CSV, JSON, or PDF result files here
├── scripts/
│   ├── check_bteb.py                 # Auto-checks bteb.gov.bd for new public result PDFs
│   └── parse_results.py              # Parses CSV/JSON/PDF -> ranked JSON + rebuilds manifest.json
├── data/
│   ├── manifest.json                 # Auto-generated branded dataset index
│   ├── boards/                       # SSC / HSC JSON datasets
│   └── bteb/                         # BTEB Diploma JSON datasets
├── state/                            # Auto-tracked seen URLs & processed file hashes
└── .github/workflows/auto-update.yml # Runs every 6 hours + whenever inbox/ changes
```

---

## Quick Setup (After Creating Your GitHub Repo)

1. **Push all files (including hidden `.github/` folder):**
   ```powershell
   git init
   git branch -M main
   git add .
   git commit -m "feat: initial release — BoardRankBD By Ashraf's Knowledge !!!"
   git remote add origin https://github.com/ashraf3565/<YOUR-REPO-NAME>.git
   git push -u origin main
   ```
   *(Replace `<YOUR-REPO-NAME>` with your exact repository name, e.g. `BoardRankBD`.)*

2. **Enable GitHub Actions Write Permission:**
   - **Settings → Actions → General → Workflow permissions**
   - Select **Read and write permissions** → **Save**.

3. **Turn On GitHub Pages:**
   - **Settings → Pages → Source:** *Deploy from a branch*
   - Branch: **`main`**, Folder: **`/ (root)`** → **Save**.
   - Live URL: `https://ashraf3565.github.io/<YOUR-REPO-NAME>/`

4. **Trigger First Auto-Update:**
   - **Actions** tab → **Auto Update — BoardRankBD By Ashraf's Knowledge !!!** → **Run workflow**.

---

## Adding Real Public Datasets
Drop any public CSV, JSON, or PDF into `inbox/` and commit! Include board/exam/year in filenames for automatic metadata detection:
- `chattogram_ssc_2026.csv`
- `dhaka_hsc_2025.pdf`
- `bteb_diploma_4th_reg2022_2026.pdf`

---

## Disclaimer
- **Unofficial Portal:** **BoardRankBD By Ashraf's Knowledge !!!** is an independent analytics & lookup project and is **not** affiliated with any Bangladesh Education Board or BTEB.
- **No CAPTCHA Bypass / Bulk Personal Scraping:** `scripts/check_bteb.py` only inspects public PDF links posted on `bteb.gov.bd`. Official individual portals (`educationboardresults.gov.bd`, `eboardresults.com`, `result.bteb.gov.bd`) use security checks and are never auto-scraped.

---

Made with dedication by **Ashraf's Knowledge !!!**
