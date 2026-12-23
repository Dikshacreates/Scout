# Scout
A weekly shortlist of early-stage Indian consumer startups, from public news.

## Set up (about 15 minutes, on a laptop)
1. Create a new repository on github.com.
2. Upload scout.py and README.md.
3. Add file > Create new file, name it `.github/workflows/scout.yml`, paste in that file.
4. Settings > General: make sure Issues is on.
5. Optional, paid: Settings > Secrets and variables > Actions > add ANTHROPIC_API_KEY.
6. Actions tab > Scout > Run workflow. The shortlist appears under Issues.

## Design choices
- Public news only, so no confidential data. It misses startups nobody has written about.
- Transparent point scoring picks the list; AI only comments on it.
- Weekly, to keep noise low.

## Known limits
Headlines only. Scores are keyword-based and will sometimes be wrong.
