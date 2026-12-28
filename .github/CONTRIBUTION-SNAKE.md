# Contribution snake setup

## Repository layout

```text
.
├── .github/
│   ├── scripts/
│   │   └── style-snake.py
│   └── workflows/
│       └── contribution-snake.yml
└── README.md
```

The workflow generates two animated SVGs and publishes only those files to the
`output` branch:

- `github-contribution-snake.svg`
- `github-contribution-snake-dark.svg`

## Setup

1. Create a **public** repository named `karthikprabhu641-creator` under the
   `karthikprabhu641-creator` account. This exact-name repository is required
   for GitHub to display this profile README.
2. Add the workflow, styling script, and README from this repository to its
   default branch. The workflow currently checks out the repository's default
   branch and uses the username `karthikprabhu641-creator`.
3. In the profile repository, open **Settings → Actions → General → Workflow
   permissions** and enable **Read and write permissions**. This lets the
   built-in `GITHUB_TOKEN` publish the generated files.
4. Open **Actions → Generate contribution snake → Run workflow** to create the
   first set of SVGs. Confirm both files appear on the `output` branch.
5. The workflow then refreshes them daily at 00:17 UTC. No personal access
   token, paid API, or external database is needed.

The snake action fetches the public contribution calendar for the configured
username. To include private activity in GitHub's displayed contribution
counts, enable **Include private contributions on my profile** in the profile
contribution settings; the graph shows aggregate counts only.

## Troubleshooting

- **Workflow cannot publish:** check that repository Actions are enabled and
  the workflow permissions are set to **Read and write**. The workflow has
  `contents: write`; do not replace `GITHUB_TOKEN` with a personal token.
- **The `output` branch or SVG links are missing:** run the workflow manually
  once and confirm it completed successfully. The branch and files are created
  by that first successful run.
- **The README shows a broken image:** confirm both SVG filenames on the
  `output` branch exactly match the README URLs. GitHub may take a short time to
  refresh its image cache after publishing.
- **The snake has no or little activity to cross:** check that the username is
  correct and that the GitHub contribution graph has activity. The snake can
  only use contributions GitHub includes in that graph.
- **Styling step reports an unexpected SVG structure:** the script deliberately
  stops rather than silently publishing unstyled images. Check for an upstream
  `Platane/snk` SVG format change before updating its class selectors.
- **Daily run did not start at the expected time:** scheduled workflows use
  UTC and GitHub may delay them during periods of high load. Use
  **Run workflow** to refresh immediately.
